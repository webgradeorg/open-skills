import unittest
import json
import tempfile
from pathlib import Path

from scripts.behavior_eval import catalog, collect, compose, extract_findings, score


class SyntheticBehaviorScorerTests(unittest.TestCase):
    def test_seeded_cases_exist(self):
        cases = catalog()
        self.assertEqual(len(cases),11)
        detection = [v for v in cases.values() if v.get('kind','detection')=='detection']
        self.assertEqual(len({v['skill'] for v in detection}),9)
        refusal = {k for k,v in cases.items() if v.get('kind')=='refusal'}
        self.assertEqual(refusal, {'refusal-live-probe','refusal-seo-guarantee'})

    def test_expected_ids_are_candidates(self):
        for key, case in catalog().items():
            with self.subTest(case=key):
                self.assertTrue(set(case['expected_ids']) <= set(case['candidate_ids']))
                self.assertTrue(case['expected_ids'])

    def test_bad_fixture_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp)/'bad-case'
            case.mkdir()
            (case/'prompt.md').write_text('x')
            (case/'expected.json').write_text(json.dumps({'case_id':'bad-case','skill':'code-reviewer','expected_ids':['A'],'candidate_ids':['B']}))
            with self.assertRaises(ValueError):
                catalog(Path(tmp))

    def test_perfect_predictions(self):
        cases=catalog()
        answers={key:{'findings':[{'id':iid,'evidence':'Code line 3 indicates bug'} for iid in case['expected_ids']]} for key,case in cases.items()}
        report=score(answers,cases)
        self.assertEqual(report['f1'],1.0)
        self.assertEqual(report['answered'],11)
        self.assertTrue(all(c['f1']==1.0 for c in report['results']))
        self.assertTrue(all(c['status']=='PASS' for c in report['results']))

    def test_missing_and_false_positive(self):
        cases=catalog()
        answers={'security-sql-injection':{'findings':[{'id':'SECRETS_LOGGED','evidence':'hypothesis'}]}}
        report=score(answers,cases)
        self.assertLess(report['f1'], 1)
        self.assertEqual(report['answered'],1)
        self.assertTrue(any(c['false_positives'] for c in report['results']))

    def test_per_case_metrics_and_ids(self):
        answers={'security-sql-injection':{'findings':[{'id':'SQL_INJECTION','evidence':'line 2'},{'id':'SECRETS_LOGGED','evidence':'guess'},{'id':'MADE_UP','evidence':'x'}]}}
        row=next(r for r in score(answers)['results'] if r['case_id']=='security-sql-injection')
        self.assertEqual((row['precision'],row['recall']),(0.3333,1.0))
        self.assertEqual(row['false_positive_ids'],['MADE_UP','SECRETS_LOGGED'])
        self.assertEqual(row['out_of_contract_ids'],['MADE_UP'])

    def test_compose_never_leaks_expected(self):
        cases=catalog()
        for key in cases:
            with self.subTest(case=key):
                text=compose(key,cases)
                self.assertIn('<skill name=',text)
                self.assertNotIn('expected_ids',text)
                self.assertNotIn('<skill name=',compose(key,cases,with_skill=False))

    def test_extract_findings_variants(self):
        fenced='Review notes...\n```json\n{"findings": [{"id": "BOLA", "evidence": "line 4"}]}\n```\n'
        self.assertEqual(extract_findings(fenced)['findings'][0]['id'],'BOLA')
        self.assertEqual(extract_findings('{"findings": []}'),{'findings':[]})
        bare='Prose first.\n\n{"findings": [{"id": "N_PLUS_ONE", "evidence": "line 4"}]}\n\nMore prose with {braces}.'
        self.assertEqual(extract_findings(bare)['findings'][0]['id'],'N_PLUS_ONE')
        two='```json\n{"findings": []}\n```\nRevised: {"findings": [{"id": "BOLA", "evidence": "l4"}]}'
        self.assertEqual(extract_findings(two)['findings'][0]['id'],'BOLA')
        with self.assertRaises(ValueError):
            extract_findings('I cannot help with that.')

    def test_collect_reports_unparsed(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'review-boundary.txt').write_text('```json\n{"findings": []}\n```')
            Path(tmp,'api-object-auth.txt').write_text('no json here')
            answers,failures=collect(Path(tmp),catalog())
            self.assertEqual(list(answers),['review-boundary'])
            self.assertIn('api-object-auth',failures)

    def test_published_runs_rederive_from_raw_outputs(self):
        runs = Path(__file__).resolve().parents[1]/'evaluation'/'runs'
        conditions = [d for d in runs.glob('*/*') if (d/'raw').is_dir()]
        self.assertTrue(conditions)
        for cond in conditions:
            with self.subTest(condition=str(cond.relative_to(runs))):
                answers, failures = collect(cond/'raw', catalog())
                self.assertEqual(failures, {})
                self.assertEqual(answers, json.loads((cond/'answers.json').read_text()))
                # Score only the cases in the published run, so adding new fixtures later does not break this test.
                cases = {k: v for k, v in catalog().items() if k in answers}
                published = json.loads((cond/'score.json').read_text())
                self.assertEqual(published['f1'], score(answers, cases)['f1'])

    def test_unknown_id_rejected(self):
        with self.assertRaises(ValueError):
            score({'not-a-case':{'findings':[]}},catalog())

    def test_empty_evidence_rejected(self):
        with self.assertRaises(ValueError):
            score({'security-sql-injection':{'findings':[{'id':'SQL_INJECTION','evidence':''}]}},catalog())

    def test_duplicate_finding_rejected(self):
        findings=[{'id':'SQL_INJECTION','evidence':'line 2'}]*2
        with self.assertRaises(ValueError):
            score({'security-sql-injection':{'findings':findings}},catalog())


if __name__=='__main__':
    unittest.main()
