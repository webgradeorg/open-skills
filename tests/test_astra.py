import json
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

from astra.cli import cli, _verify, calculate_grade, HandoffError


class AstraStateMachineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.runs = self.root / 'runs'
        self.requirements = self.root / 'requirements.md'
        self.requirements.write_text('Build a secure API endpoint.\n')
        self.criteria = self.root / 'criteria.json'
        self.criteria.write_text(json.dumps([{'id':'C1','text':'Enforce ownership','mandatory':True}, {'id':'C2','text':'Support pagination','mandatory':False}]))
        self.plan = {'evaluator_id':'reviewer-2','agent_session':'review-session','tests':[
            {'id':'T1','criterion_id':'C1','kind':'negative','description':'deny cross-account reads','method':'separate owner fixtures'},
            {'id':'T2','criterion_id':'C1','kind':'regression','description':'owner reads succeed','method':'fresh fixture'},
            {'id':'T3','criterion_id':'C2','kind':'positive','description':'paged results','method':'list 2 pages'},
        ]}
        self.submission = {'implementer_id':'coder-1','agent_session':'coding-session','revision':'abc123','changed_files':['api.py'],'summary':'Endpoint ownership checks'}
        self.evaluation = {'evaluator_id':'reviewer-2','agent_session':'review-session','reviewed_revision':'abc123',
            'test_results': [{'id': t['id'],'status':'PASS','evidence':'fresh checkout test log at logs/'+t['id']+'.txt'} for t in self.plan['tests']],
            'dimensions':{d:{'score':4,'evidence':'fresh reviewer trace /mnt/artifact'} for d in ('functional','security','testing','maintainability','operations')},
            'blockers':[], 'isolation':{'fresh_checkout':True,'separate_context':True,'independent_test_authorship':True},
            'review_notes':'Independent inspection and test execution claimed by reviewer; identity not cryptographically verified.'}

    def file(self, name, data):
        path = self.root / (name + '.json')
        path.write_text(json.dumps(data), encoding='utf8')
        return path

    def run_cli(self, command, *extra):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli(['--runs-dir', str(self.runs), command, 'TASK-001', *[str(x) for x in extra]])
        return code, out.getvalue(), err.getvalue()

    def init(self):
        return self.run_cli('init','--requirements', self.requirements, '--criteria',self.criteria,'--implementer','coder-1','--evaluator','reviewer-2','--repo-revision','parent-sha')

    def plan_stage(self):
        self.assertEqual(self.init()[0], 0)
        return self.run_cli('plan','--input',self.file('plan',self.plan))

    def submit_stage(self):
        self.assertEqual(self.plan_stage()[0], 0)
        return self.run_cli('submit','--input',self.file('submission',self.submission))

    def test_end_to_end_status_and_human_approval(self):
        self.assertEqual(self.submit_stage()[0], 0)
        code, output, err = self.run_cli('grade','--input', self.file('evaluation', self.evaluation))
        self.assertEqual(code,0,err)
        self.assertEqual(json.loads(output)['grade']['decision'],'PASS')
        code, output, err = self.run_cli('approve','--by','release-owner','--decision','approve','--reason','Accepted for staging')
        self.assertEqual(code,0,err)
        code, output, err = self.run_cli('status')
        self.assertEqual(code,0,err)
        self.assertEqual(json.loads(output)['next'],'complete')
        self.assertFalse(_verify(self.runs / 'TASK-001')[0]['approval']['release_executed'])

    def test_missing_plan_before_submit(self):
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.run_cli('submit','--input',self.file('submission',self.submission))[0],2)

    def test_plan_requires_negative_test(self):
        self.plan['tests'][0]['kind']='positive'
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.run_cli('plan','--input',self.file('plan',self.plan))[0], 2)

    def test_plan_requires_mandatory_criterion_covered(self):
        for t in self.plan['tests']:
            t['criterion_id']='C2'
        self.assertEqual(self.init()[0], 0)
        self.assertEqual(self.run_cli('plan','--input',self.file('plan',self.plan))[0], 2)

    def test_no_self_approval_ids(self):
        self.assertEqual(self.submit_stage()[0],0)
        self.assertEqual(self.run_cli('grade','--input',self.file('evaluation',self.evaluation))[0],0)
        self.assertEqual(self.run_cli('approve','--by','coder-1','--decision','approve','--reason','self-reviewed')[0],2)

    def test_grade_bad_submission_revision(self):
        self.assertEqual(self.submit_stage()[0],0)
        self.evaluation['reviewed_revision']='different'
        self.assertEqual(self.run_cli('grade','--input',self.file('evaluation',self.evaluation))[0],2)

    def test_grade_mandatory_failure_overrides_high_score(self):
        self.assertEqual(self.submit_stage()[0],0)
        self.evaluation['test_results'][0]['status']='FAIL'
        code,out,err=self.run_cli('grade','--input',self.file('evaluation',self.evaluation))
        self.assertEqual(code,0,err)
        self.assertEqual(json.loads(out)['grade']['decision'],'FAIL')
        self.assertEqual(self.run_cli('approve','--by','release-owner','--decision','approve','--reason','No')[0],2)

    def test_grade_unassessed_inconclusive(self):
        self.assertEqual(self.submit_stage()[0],0)
        self.evaluation['dimensions']['security']['score']=None
        code,out,_=self.run_cli('grade','--input',self.file('evaluation',self.evaluation))
        self.assertEqual(code,0)
        self.assertEqual(json.loads(out)['grade']['decision'],'INCONCLUSIVE')
        self.assertIsNone(json.loads(out)['grade']['score'])

    def test_grade_taints_independence(self):
        self.assertEqual(self.submit_stage()[0],0)
        self.evaluation['isolation']['fresh_checkout']=False
        code,out,_=self.run_cli('grade','--input',self.file('evaluation',self.evaluation))
        self.assertEqual(code,0)
        self.assertEqual(json.loads(out)['grade']['decision'],'CONDITIONAL')
        self.assertEqual(self.run_cli('approve','--by','release-owner','--decision','approve','--reason','Accept limited independence')[0],2)
        self.assertEqual(self.run_cli('approve','--by','release-owner','--decision','approve','--reason','Accept limited independence','--accept-conditions')[0],0)

    def test_reject_same_implementer_evaluator(self):
        self.assertEqual(self.run_cli('init','--requirements',self.requirements,'--criteria',self.criteria,'--implementer','same','--evaluator','same','--repo-revision','sha')[0],2)

    def test_reject_same_agent_session(self):
        self.assertEqual(self.plan_stage()[0],0)
        self.submission['agent_session']='review-session'
        self.assertEqual(self.run_cli('submit','--input',self.file('submission',self.submission))[0],2)

    def test_baseline_integrity_check(self):
        self.assertEqual(self.init()[0],0)
        baseline=self.runs/'TASK-001'/'baseline.json'
        data=json.loads(baseline.read_text())
        data['payload']['requirements']='changed'
        baseline.write_text(json.dumps(data))
        self.assertEqual(self.run_cli('status')[0],2)

    def test_mutation_of_frozen_plan_detected(self):
        self.assertEqual(self.plan_stage()[0],0)
        plan=self.runs/'TASK-001'/'plan.json'
        doc=json.loads(plan.read_text())
        doc['payload']['tests'][0]['description']='hidden change'
        plan.write_text(json.dumps(doc))
        self.assertEqual(self.run_cli('submit','--input',self.file('submission',self.submission))[0],2)

    def test_immutable_stages(self):
        self.assertEqual(self.plan_stage()[0],0)
        self.assertEqual(self.run_cli('plan','--input',self.file('plan',self.plan))[0],2)

    def test_missing_criteria_rejected(self):
        self.criteria.write_text('[]')
        self.assertEqual(self.init()[0],2)


if __name__ == '__main__':
    unittest.main()
