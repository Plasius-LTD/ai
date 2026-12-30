"""CPU-only requirements for public ablations; never a model-quality result."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import factor_study as study
import training


class FactorStudyTests(unittest.TestCase):
    def packed(self):
        return {"tokens": [7,8,9], "positions": [1,2], "ranges": [[0,2]], "contextTokens":1,"packetDigest":"request-digest"}

    def test_future_padding_keeps_every_original_token_position_and_choice(self):
        p=self.packed();before=copy.deepcopy(p);result=study.pad_future(p,4096,32)
        self.assertEqual(p,before);self.assertEqual(result["tokens"][:3],p["tokens"])
        self.assertEqual(result["tokens"][3:],[0]*29);self.assertEqual(result["positions"],p["positions"])
        self.assertEqual(result["ranges"],p["ranges"]);self.assertEqual(result["encodedTokens"],3)
        self.assertEqual(result["paddingTokens"],29);self.assertEqual(result["preparedTokens"],32)
        result["positions"][0]=0;self.assertEqual(p["positions"],[1,2])

    def test_padding_respects_the_original_cap_without_truncation_or_relocated_queries(self):
        self.assertEqual(len(study.pad_future(self.packed(),31,32)["tokens"]),31)
        for p,cap,bucket in [(self.packed(),2,32),(self.packed(),4096,0),({**self.packed(),"positions":[3]},4096,32),({**self.packed(),"tokens":[]},4096,32),({**self.packed(),"tokens":[True]},4096,32),({**self.packed(),"positions":[-1]},4096,32)]:
            with self.assertRaises(ValueError):study.pad_future(p,cap,bucket)

    def test_comparison_reports_compatibility_without_turning_agreement_into_correctness(self):
        a={"scores":[1.,2.],"selected":{"mode":"act"},"rawIntent":{"mode":"act"},"exactIR":False,"actualBackbonePythonForwards":1,"error":None}
        b=copy.deepcopy(a);r=study.compare_pair(a,b,1e-4)
        self.assertTrue(r["compatible"]);self.assertFalse(r["semanticQualified"])
        b["scores"][0]+=0.1;self.assertFalse(study.compare_pair(a,b,1e-4)["compatible"])
        b=copy.deepcopy(a);b["selected"]={"mode":"wait"};self.assertFalse(study.compare_pair(a,b,1e-4)["compatible"])
        b=copy.deepcopy(a);b["rawIntent"]={"mode":"wait"};self.assertFalse(study.compare_pair(a,b,1e-4)["compatible"])
        for scores in [None,[],[float("nan"),2.],[1.]]:
            self.assertFalse(study.compare_pair(a,{**a,"scores":scores},1e-4)["compatible"])
        with self.assertRaises(ValueError):study.compare_pair(a,a,-1)

    def test_failed_or_multiple_forwards_cannot_establish_padding_compatibility(self):
        a={"scores":[1.,2.],"selected":{"mode":"act"},"rawIntent":{"mode":"act"},"actualBackbonePythonForwards":1,"error":None}
        for patch_value in [{"actualBackbonePythonForwards":0},{"actualBackbonePythonForwards":2},{"actualBackbonePythonForwards":None},{"error":"failed"},{"selected":None,"rawIntent":None}]:
            b={**a,**patch_value};self.assertFalse(study.compare_pair(b,b)["compatible"])

    def test_existing_execution_evidence_is_never_overwritten_by_a_retry(self):
        import sys
        with tempfile.TemporaryDirectory() as root:
            root=Path(root);(root/"study.json").write_text(json.dumps({"sources":{}}));(root/"window.json").write_text("{}")
            prior=root/"A-execution.json";prior.write_text("retained failed evidence")
            with patch.object(study,"verify_study"),patch.object(study,"run_guarded") as run,patch.object(sys,"argv",["study","run","--study",str(root/"study.json"),"--window",str(root/"window.json"),"--arm","A"]):
                with self.assertRaises(SystemExit):study.main()
                run.assert_not_called()
            self.assertEqual(prior.read_text(),"retained failed evidence")

    def test_longer_training_changes_only_the_fixed_horizon_and_preserves_the_control(self):
        c={"version":training.VERSION,"updates":200,"batchSize":4,"seed":17,"optimizer":dict(training.OPTIMIZER),"evaluateDevelopment":False,"sourceFiles":{"old":"hash"},"dataFiles":{"training.jsonl":"hash"}}
        before=copy.deepcopy(c);b=study.extended_training_config(c)
        self.assertEqual(c,before);self.assertEqual(b,{**c,"updates":3000})
        self.assertEqual(training.plan_batches(12000,3000,4,17)[:200],training.plan_batches(12000,200,4,17))
        for patch_value in [{"updates":100},{"batchSize":8},{"seed":18},{"evaluateDevelopment":True},{"version":"other"},{"optimizer":{}}]:
            with self.assertRaises(ValueError):study.extended_training_config({**c,**patch_value})

    def test_window_is_not_inferred_from_elapsed_time_or_an_idle_process_snapshot(self):
        w={"id":"window","approvalRef":"explicit-root-approval","confirmed":True,"startUtcMs":1000,"endUtcMs":10000}
        self.assertEqual(study.validate_window(w,2000),8000)
        for raw,now in [(None,2000),({},2000),({**w,"confirmed":False},2000),({**w,"confirmed":"true"},2000),(w,999),(w,10000),({**w,"approvalRef":""},2000),({**w,"endUtcMs":float("inf")},2000),({**w,"extra":True},2000)]:
            with self.assertRaises(ValueError):study.validate_window(raw,now)

    def test_source_manifest_includes_new_and_original_runtime_and_rejects_drift(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"source.py";p.write_text("original")
            sealed=study.hash_sources([p]);study.verify_sources(sealed)
            p.write_text("changed")
            with self.assertRaises(RuntimeError):study.verify_sources(sealed)
            with self.assertRaises(ValueError):study.hash_sources([])

    def test_unconfirmed_window_or_source_drift_prevents_worker_creation(self):
        starter=unittest.mock.Mock()
        with self.assertRaises(ValueError):study.run_guarded(["unused"],{}, {}, clock=lambda:2,starter=starter)
        starter.assert_not_called()
        w={"id":"window","approvalRef":"root","confirmed":True,"startUtcMs":0,"endUtcMs":10000}
        with self.assertRaises(RuntimeError):study.run_guarded(["unused"],w,{"/missing/source":"0"*64},clock=lambda:2,starter=starter)
        starter.assert_not_called()

    def test_guard_completion_failure_foreign_work_expiry_and_post_result_source_drift(self):
        import os
        class Child:
            pid=424242
            def __init__(self,code=0):self.code=code
            def poll(self):return self.code
        window={"id":"cpu-fixture","approvalRef":"cpu-fixture-not-real-admission","confirmed":True,"startUtcMs":0,"endUtcMs":10000}
        with tempfile.TemporaryDirectory() as root:
            source=Path(root)/"s.py";source.write_text("sealed");sealed=study.hash_sources([source])
            for code,expected in [(0,"finished"),(7,"failed")]:
                child=Child(code);starter=unittest.mock.Mock(return_value=child)
                r=study.run_guarded(["cpu-fixture"],window,sealed,clock=lambda:2,starter=starter,processes=lambda:{})
                self.assertEqual(r["status"],expected);self.assertFalse(r["qualified"]);starter.assert_called_once_with(["cpu-fixture"],start_new_session=True)
            starter=unittest.mock.Mock();r=study.run_guarded([],window,sealed,clock=lambda:2,starter=starter,processes=lambda:{99:{"candidate":True,"pid":99}})
            self.assertEqual(r["reason"],"foreign-resource-process");starter.assert_not_called()
            for reason in ["foreign","expired","backwards","inspection","drift"]:
                child=Child(None if reason!="drift" else 0);calls=[0]
                def processes():
                    calls[0]+=1
                    if calls[0]==1:return {}
                    if reason=="foreign":return {99:{"candidate":True,"pid":99}}
                    if reason=="inspection":raise OSError("CPU fixture")
                    if reason=="drift":source.write_text("changed")
                    return {os.getpid():{"candidate":True,"pid":os.getpid()},child.pid:{"candidate":True,"pid":child.pid}}
                times=iter([2,11] if reason=="expired" else [2,1] if reason=="backwards" else [2,2])
                def stop(target):self.assertIs(target,child);child.code=-2
                with patch.object(study,"stop_owned",stop):
                    r=study.run_guarded([],window,sealed,clock=lambda:next(times),starter=lambda *a,**kw:child,processes=processes)
                self.assertNotEqual(r["status"],"finished");self.assertFalse(r["qualified"])
                source.write_text("sealed")

    def test_guard_keeps_monitoring_a_running_owned_worker_until_actual_settlement(self):
        class Child:
            pid=424242;code=None
            def poll(self):return self.code
        child=Child();ticks=[];window={"id":"cpu-fixture","approvalRef":"cpu-fixture-only","confirmed":True,"startUtcMs":0,"endUtcMs":10000}
        def tick(duration):
            ticks.append(duration)
            if len(ticks)==2:child.code=0
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"worker.py";path.write_text("CPU fixture")
            with patch.object(study,"stop_owned") as stop:
                result=study.run_guarded([],window,study.hash_sources([path]),clock=lambda:2,starter=lambda *a,**kw:child,processes=lambda:{},sleep=tick)
            self.assertEqual(result["status"],"finished");self.assertEqual(ticks,[.2,.2]);stop.assert_not_called()

    def test_stopping_is_limited_to_the_owned_child_session_and_escalates_only_when_needed(self):
        class Child:
            pid=424242
            code=None
            def poll(self):return self.code
            def wait(self,timeout):
                self.calls+=1
                if self.calls<3:raise study.subprocess.TimeoutExpired("owned-cpu-fixture",timeout)
                self.code=-9;return self.code
            calls=0
        child=Child()
        with patch.object(study.os,"killpg") as kill:
            study.stop_owned(child);self.assertEqual([c.args[0] for c in kill.call_args_list],[child.pid]*3)
            study.stop_owned(child);self.assertEqual(kill.call_count,3)
        child=Child();child.wait=unittest.mock.Mock(side_effect=study.subprocess.TimeoutExpired("owned",5))
        with patch.object(study.os,"killpg"),self.assertRaises(RuntimeError):study.stop_owned(child)

    def test_inventory_uses_only_process_metadata_and_reuses_the_existing_parser(self):
        result=unittest.mock.Mock(stdout="42 1 /usr/bin/python3\n43 1 /usr/bin/normal\n")
        with patch.object(study.subprocess,"run",return_value=result) as run:
            rows=study.inventory();self.assertTrue(rows[42]["candidate"]);self.assertFalse(rows[43]["candidate"])
            self.assertEqual(run.call_args.args[0],["/bin/ps","-axo","pid=,ppid=,comm="])

    def test_cpu_diagnostic_retains_both_arms_tokens_and_zero_independence_without_qualifying_a_stub(self):
        import types
        import dataset
        from test_training import Tokenizer
        from test_evaluation import EvaluationTests
        with tempfile.TemporaryDirectory() as root:
            helper=EvaluationTests();self.addCleanup(helper.doCleanups);root=Path(root)
            cfg,admission,checkpoint=helper.checkpoint(root)
            window={"id":"cpu-fixture"};study_input={"originalConfig":cfg,"checkpoint":str(checkpoint),"originalAdmission":{"baseFiles":admission["baseFiles"]},"diagnosticRows":8,"scoreTolerance":1e-4}
            calls=[];closed=[]
            def score(packed,positions):
                calls.append(packed);values=[0.]*len(positions)
                for start,end in packed["ranges"]:values[start]=10.
                return {"scores":values,"actualBackbonePythonForwards":1}
            runtime=types.SimpleNamespace(backend="cpu-contract-fixture",tokenizer=Tokenizer(),score=score,close=lambda:closed.append(True))
            with patch.object(study,"verify_study"):
                result=study.diagnostic(study_input,window,root/"diagnostic",loader=lambda *a:runtime)
            self.assertEqual(len(calls),16);self.assertTrue(result["allPaddingCompatible"]);self.assertFalse(result["qualified"]);self.assertEqual(result["backend"],"cpu-contract-fixture");self.assertEqual(closed,[True])
            for arm in ["control","padded"]:
                rows=[json.loads(x) for x in (root/"diagnostic"/(arm+".jsonl")).read_text().splitlines()]
                self.assertEqual(len(rows),8)
                for row in rows:
                    counts=row["computeAccounting"];self.assertEqual(counts["encodedTokens"],row["inputTokens"]);self.assertEqual(counts["processedTokens"],counts["encodedTokens"]+counts["paddingTokens"]);self.assertEqual(row["independentSamples"],0);self.assertFalse(row["qualified"])

            bad_runtime=types.SimpleNamespace(backend="cpu-contract-fixture",tokenizer=Tokenizer(),score=lambda packed,positions:{"scores":[float(i) for i in range(len(positions))],"actualBackbonePythonForwards":2},close=lambda:None)
            with patch.object(study,"verify_study"):
                failed=study.diagnostic(study_input,window,root/"failed-diagnostic",loader=lambda *a:bad_runtime)
            self.assertFalse(failed["allPaddingCompatible"])
            failed_row=json.loads((root/"failed-diagnostic/control.jsonl").read_text().splitlines()[0])
            self.assertEqual(failed_row["actualBackbonePythonForwards"],2);self.assertIsNone(failed_row["computeAccounting"]["processedTokens"])

    def test_preparation_and_verification_bind_full_data_checkpoint_and_unchanged_prefix_before_models(self):
        import dataset
        import domain
        import protocol
        import shutil
        from test_evaluation import EvaluationTests
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);helper=EvaluationTests();self.addCleanup(helper.doCleanups)
            _,_,checkpoint=helper.checkpoint(root);shutil.rmtree(root/"data");dataset.write_dataset(root/"data",12000,3000)
            config=training.proposed_config(root/"data",root/"base")
            pilot={"sourceDigest":protocol.digest(config["sourceFiles"]),"dataDigest":protocol.digest(config["dataFiles"]),"configDigest":protocol.digest(config),"baseFiles":{"public-stub":training.sha(root/"base/public-stub")},"resourceAdmissionId":"cpu-fixture-not-real-resource-authority","purpose":"public-semantic-factor-pilot"}
            audit={"trainingRows":12000,"developmentRows":3000,"maxTrainingTokens":1400,"maxDevelopmentTokens":1400,"truncated":0,"backbonePasses":0}
            for name,value in [("config",config),("admission",pilot),("completion",{"completedUpdates":200,"plannedUpdates":200,"checkpointWritten":True}),("token-audit",audit),("batch-plan",training.plan_batches(12000,200,4,17))]:study.write_json(checkpoint/(name+".json"),value)
            metadata={"version":training.VERSION,"variant":config["variant"],"completedUpdates":200,"seed":17,"initialTrainableKeys":["w"],"sourceDigest":pilot["sourceDigest"],"dataDigest":pilot["dataDigest"],"configDigest":pilot["configDigest"],"baseFiles":pilot["baseFiles"],"modelSha256":training.sha(checkpoint/"model.safetensors"),"tokenAuditDigest":training.sha(checkpoint/"token-audit.json"),"batchPlanDigest":training.sha(checkpoint/"batch-plan.json"),"optimizer":config["optimizer"],"groupedFields":[g["id"] for g in domain.groups()],"developmentEvaluated":False,"qualified":False}
            study.write_json(checkpoint/"checkpoint-metadata.json",metadata)
            declaration=study.prepare(checkpoint,root/"study")
            self.assertFalse(declaration["qualified"]);self.assertEqual(declaration["resourceWindow"],"pending");self.assertEqual(declaration["originalWeightsSha256"],metadata["modelSha256"])
            window={"id":"cpu-fixture","approvalRef":"cpu-fixture-only","confirmed":True,"startUtcMs":0,"endUtcMs":10000}
            with patch.object(study.time,"time",return_value=2):study.verify_study(declaration,window)
            for patch_value in [{"version":"other"},{"diagnosticRows":1},{"paddingBucket":1},{"scoreTolerance":0.1},{"extendedUpdates":2},{"qualified":True}]:
                with self.assertRaises(RuntimeError):study.verify_study({**declaration,**patch_value},window)
            with patch.object(study.training,"read_rows",side_effect=[dataset.rows("training",16),dataset.rows("development",12)]),self.assertRaises(RuntimeError):study.prepare(checkpoint,root/"cut-population-rejected")
            original_plan=training.plan_batches
            def changed_prefix(size,updates,batch,seed):
                plan=original_plan(size,updates,batch,seed)
                return list(reversed(plan)) if updates==3000 else plan
            with patch.object(training,"plan_batches",changed_prefix),self.assertRaises(RuntimeError):study.prepare(checkpoint,root/"changed-prefix-rejected")
            partial=copy.deepcopy(declaration);partial["sources"].pop(str(Path(study.__file__).resolve()))
            with patch.object(study.time,"time",return_value=2),self.assertRaises(RuntimeError):study.verify_study(partial,window)
            (checkpoint/"model.safetensors").write_text("drift")
            with patch.object(study.time,"time",return_value=2),self.assertRaises(RuntimeError):study.verify_study(declaration,window)
            with self.assertRaises(RuntimeError):study.prepare(checkpoint,root/"never-prepared")

    def test_workers_delegate_to_the_original_checked_training_and_full_evaluation_without_label_repair(self):
        config={"version":training.VERSION,"updates":200,"batchSize":4,"seed":17,"optimizer":dict(training.OPTIMIZER),"evaluateDevelopment":False,"dataFiles":{"training.jsonl":"hash"}}
        declaration={"originalConfig":config,"originalAdmission":{"baseFiles":{"file":"hash"},"resourceAdmissionId":"old"}}
        window={"id":"cpu-fixture"}
        with patch.object(study,"verify_study"),patch.object(study,"diagnostic",return_value={"qualified":False}) as diagnostic:
            study.worker(declaration,window,"A","output");diagnostic.assert_called_once()
        with patch.object(study,"verify_study"),patch.object(study.training,"run_training",return_value={"qualified":False}) as run:
            study.worker(declaration,window,"B","output");self.assertEqual(run.call_args.args[0]["updates"],3000);self.assertEqual(run.call_args.args[1]["resourceAdmissionId"],"cpu-fixture")
        with patch.object(study,"verify_study"),patch.object(study,"development_admission",return_value={}) as admission,patch.object(study.evaluation,"run",return_value={"qualified":False}) as run:
            study.worker(declaration,window,"B-evaluate","output/B-evaluate");self.assertEqual(str(run.call_args.args[2]),"output/B");self.assertEqual(run.call_args.args[0]["updates"],3000);admission.assert_called_once()
        with patch.object(study,"verify_study"),self.assertRaises(ValueError):study.worker(declaration,window,"other","output")

    def test_cli_requires_immutable_study_binding_and_preserves_guard_outcomes(self):
        import sys
        from contextlib import redirect_stdout,redirect_stderr
        from io import StringIO
        for args in [["prepare"],["run"],["worker"]]:
            with patch.object(sys,"argv",["study",*args]),redirect_stderr(StringIO()),self.assertRaises(SystemExit):study.main()
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/"study.json").write_text(json.dumps({"sources":{"source":"hash"}}));(root/"window.json").write_text("{}")
            base=["study","run","--study",str(root/"study.json"),"--window",str(root/"window.json"),"--arm","A"]
            with patch.object(sys,"argv",base),patch.object(study,"verify_study"),patch.object(study,"run_guarded",return_value={"status":"finished","qualified":False}) as run,redirect_stdout(StringIO()):
                study.main();self.assertIn("--expected-study-sha",run.call_args.args[0]);self.assertEqual(json.loads((root/"A-execution.json").read_text())["status"],"finished")
            base[1]="worker"
            with patch.object(sys,"argv",base),redirect_stderr(StringIO()),self.assertRaises(SystemExit):study.main()
            with patch.object(sys,"argv",base+["--expected-study-sha",training.sha(root/"study.json")]),patch.object(study,"verify_study"),patch.object(study,"worker",return_value={"qualified":False}) as worker,redirect_stdout(StringIO()):study.main();worker.assert_called_once()
            base[1]="run";base[-1]="B"
            with patch.object(sys,"argv",base),patch.object(study,"verify_study"),patch.object(study,"run_guarded",return_value={"status":"stopped","qualified":False}),redirect_stdout(StringIO()),self.assertRaises(SystemExit):study.main()
            with patch.object(sys,"argv",["study","prepare","--checkpoint","fake","--destination","fake"]),patch.object(study,"prepare",return_value={"sources":{}}),redirect_stdout(StringIO()):study.main()

    def test_model_adapter_shape_finiteness_counts_failures_and_cleanup_with_explicit_cpu_doubles(self):
        import sys,types
        import evaluate_checkpoint as evaluation
        class Weight:
            shape=(1,);dtype="float32"
        class Value:
            def item(self):return True
        class Output:
            def __getitem__(self,key):return self
            def tolist(self):return [1.,2.]
        class Backbone:
            def __call__(self,tokens):return tokens
        class Model:
            def __init__(self):self.backbone=types.SimpleNamespace(model=Backbone());self.fail=False;self.loaded=None
            def trainable_parameters(self):return {"w":Weight()}
            def load_weights(self,weights,strict):self.loaded=(weights,strict)
            def eval(self):pass
            def parameters(self):return {}
            def __call__(self,tokens,positions,valid):
                self.backbone.model(tokens)
                if self.fail:raise ValueError("explicit CPU forward failure")
                return Output()
        model=Model();clear=[];factory=types.SimpleNamespace(build_scorer=lambda *args:(model,"cpu-tokenizer"))
        spec=types.SimpleNamespace(loader=types.SimpleNamespace(exec_module=lambda module:None))
        mx=types.ModuleType("mlx.core");mx.array=lambda x:x;mx.eval=lambda *a:None;mx.load=lambda path:{"w":Weight()};mx.isfinite=lambda p:True;mx.all=lambda p:Value();mx.clear_cache=lambda:clear.append(True)
        utils=types.ModuleType("mlx.utils");utils.tree_flatten=lambda values:list(values.items())
        mlx=types.ModuleType("mlx");mlx.core=mx
        cfg={"variant":"cpu-fixture","base":"cpu-fixture","seed":17};admission={k:"cpu-fixture" for k in ["sourceDigest","dataDigest","resourceAdmissionId"]}
        with patch.dict(sys.modules,{"mlx":mlx,"mlx.core":mx,"mlx.utils":utils}),patch.object(study.importlib.util,"spec_from_file_location",return_value=spec),patch.object(study.importlib.util,"module_from_spec",return_value=factory):
            runtime=study.load_runtime(cfg,admission,Path("cpu-checkpoint"),{"initialTrainableKeys":["w"]})
            result=runtime.score({"tokens":[1,2]},[0,1]);self.assertEqual(result["actualBackbonePythonForwards"],1);self.assertEqual(result["scores"],[1.,2.])
            model.fail=True
            with self.assertRaises(evaluation.ForwardFailure) as failed:runtime.score({"tokens":[1,2]},[0,1])
            self.assertEqual(failed.exception.actualBackbonePythonForwards,1)
            with patch.object(study.training,"BackboneCounter",side_effect=RuntimeError("CPU profiler unavailable")),self.assertRaises(evaluation.ForwardFailure) as failed:runtime.score({"tokens":[1,2]},[0,1])
            self.assertIsNone(failed.exception.actualBackbonePythonForwards)
            runtime.close();self.assertEqual(clear,[True])
            model.fail=False
            with patch.object(study.importlib.util,"spec_from_file_location",return_value=spec)as explicit:
                again=study.load_runtime(cfg,admission,Path("cpu-checkpoint"),{"initialTrainableKeys":["w"]},factory=Path("explicit-factory.py"))
                self.assertEqual(explicit.call_args.args[1],Path("explicit-factory.py"));again.close()
            self.assertEqual(clear,[True,True])
        self.assertNotIn("mlx.core",sys.modules)

    def test_importing_and_cpu_helpers_never_import_a_model(self):
        import sys
        self.assertNotIn("mlx.core",sys.modules)
        self.assertIn(str(Path(study.__file__).resolve()),study.source_paths())
        self.assertIn(str(Path(training.__file__).resolve()),study.source_paths())


if __name__=="__main__":unittest.main()
