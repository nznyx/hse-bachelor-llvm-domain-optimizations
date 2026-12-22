// Повышаем бюджет инлайнинга частых вызовов рядом с чтением токенов.
// На редких ветках запрещаем встраивать только крупные функции.
// Запускаем правило до и после обычного инлайнинга. После первого запуска
// LLVM упрощает код, поэтому состав и стоимость вызовов могут измениться.

#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/BlockFrequencyInfo.h"
#include "llvm/Analysis/InlineCost.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Plugins/PassPlugin.h"
#include "llvm/Transforms/IPO/AlwaysInliner.h"

#ifndef PARSER_INLINE_BUDGET
#define PARSER_INLINE_BUDGET 3000
#endif
#ifndef PARSER_RATE_DIVISOR
#define PARSER_RATE_DIVISOR 8
#endif

using namespace llvm;

namespace {

struct CallEdge {
    CallBase *call;
    Function *callee;
    double frequency;
};

using CallGraph = MapVector<Function *, SmallVector<CallEdge>>;

// Проверка может использовать загруженный байт через расширение или маску.
bool readsToken(Function &function) {
    for (Instruction &inst : instructions(function)) {
        if (auto *dispatch = dyn_cast<SwitchInst>(&inst);
            dispatch && dispatch->getNumCases() >= 3)
            return true;

        auto *load = dyn_cast<LoadInst>(&inst);
        if (!load || !load->isSimple() || !load->getType()->isIntegerTy(8))
            continue;
        for (User *use : load->users()) {
            if (isa<ICmpInst, SwitchInst>(use))
                return true;
            if (isa<CastInst, BinaryOperator>(use))
                for (User *next : use->users())
                    if (isa<ICmpInst, SwitchInst, GetElementPtrInst>(next))
                        return true;
        }
    }
    return false;
}

// Идём от функций чтения в обе стороны по графу вызовов.
// Частота 1 соответствует одному посещению блока на вход в функцию.
DenseSet<Function *> nearbyFunctions(const CallGraph &graph) {
    DenseSet<Function *> nearby;
    for (const auto &[function, edges] : graph)
        if (readsToken(*function))
            nearby.insert(function);

    for (unsigned step = 0; step < 3; ++step) {
        auto next = nearby;
        for (const auto &[caller, edges] : graph) {
            for (const auto &[call, callee, frequency] : edges) {
                if (nearby.contains(caller) && frequency >= 0.25)
                    next.insert(callee);
                if (nearby.contains(callee) && frequency >= 0.5)
                    next.insert(caller);
            }
        }
        nearby = std::move(next);
    }
    return nearby;
}

class ParserInlineV1 : public PassInfoMixin<ParserInlineV1> {
public:
    PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
        if (module.getProfileSummary(false) || module.getProfileSummary(true))
            return PreservedAnalyses::all();

        auto &functions = analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
        CallGraph graph;
        for (Function &function : module) {
            if (function.isDeclaration() || function.hasOptNone())
                continue;
            auto &frequencies = functions.getResult<BlockFrequencyAnalysis>(function);
            auto &edges = graph[&function];
            for (Instruction &inst : instructions(function)) {
                auto *call = dyn_cast<CallBase>(&inst);
                auto *callee = call ? call->getCalledFunction() : nullptr;
                if (!callee || callee == &function || callee->isDeclaration() || callee->hasOptNone())
                    continue;
                double visits = frequencies.getBlockFreq(call->getParent()).getFrequency();
                edges.push_back({call, callee, visits / frequencies.getEntryFreq().getFrequency()});
            }
        }

        auto nearby = nearbyFunctions(graph);
        auto assumptions = [&](Function &f) -> AssumptionCache & {
            return functions.getResult<AssumptionAnalysis>(f);
        };
        auto library = [&](Function &f) -> const TargetLibraryInfo & {
            return functions.getResult<TargetLibraryAnalysis>(f);
        };

        bool changed = false;
        for (auto &[caller, edges] : graph) {
            if (!nearby.contains(caller))
                continue;
            for (auto [call, callee, rate] : edges) {
                if (call->isNoInline() || call->hasFnAttr(Attribute::AlwaysInline) ||
                    call->isMustTailCall() || callee->isInterposable() ||
                    callee->hasFnAttribute(Attribute::NoInline) ||
                    callee->hasFnAttribute(Attribute::AlwaysInline))
                    continue;

                if (rate < 1.0 / 80) {
                    if (callee->getInstructionCount() >= 32) {
                        call->addFnAttr(Attribute::NoInline);
                        changed = true;
                    }
                    continue;
                }
                if (rate < 1.0 / PARSER_RATE_DIVISOR ||
                    (!nearby.contains(callee) && rate < 8.0 / PARSER_RATE_DIVISOR))
                    continue;

                auto &target = functions.getResult<TargetIRAnalysis>(*callee);
                auto cost = getInlineCost(*call, getInlineParams(PARSER_INLINE_BUDGET), target, assumptions, library);
                if (cost && !cost.isAlways()) {
                    call->addFnAttr(Attribute::AlwaysInline);
                    changed = true;
                }
            }
        }
        return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
    }
};

} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
    return {LLVM_PLUGIN_API_VERSION, "ParserInlineV1", "1", [](PassBuilder &builder) {
        builder.registerPipelineEarlySimplificationEPCallback(
            [](ModulePassManager &passes, OptimizationLevel level, ThinOrFullLTOPhase) {
                if (level == OptimizationLevel::O3)
                    passes.addPass(ParserInlineV1());
            });
        builder.registerOptimizerEarlyEPCallback(
            [](ModulePassManager &passes, OptimizationLevel level, ThinOrFullLTOPhase) {
                if (level == OptimizationLevel::O3) {
                    passes.addPass(ParserInlineV1());
                    passes.addPass(AlwaysInlinerPass());
                }
            });
        builder.registerPipelineParsingCallback(
            [](StringRef name, ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
                if (name != "inline-v1")
                    return false;
                passes.addPass(ParserInlineV1());
                return true;
            });
    }};
}
