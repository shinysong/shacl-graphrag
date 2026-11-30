"""Offline response-boundary tests, not real-model QA measurements."""
from copy import deepcopy
from types import SimpleNamespace as NS
import unittest

from apps.factory_lab.auto_ontology_question_result import episode_receipt


class NativeQuestionReceiptTests(unittest.TestCase):
    def setUp(self):
        self.binding = dict(workspace_id='workspace', revision=3,
                            **{k: 'a' * 64 for k in (
                                'draft_digest', 'source_sha256', 'semantic_sha256',
                                'access_scope_sha256')})

    def episode(self, payload, *, statement='SELECT name FROM products', sql=None,
                error=None, sliced=False, correction=None):
        response = NS(result=payload, statement=statement, error=error,
                      sliced=sliced, sql_correction=correction)
        return NS(reason='submitted', tool_calls=2, prediction=None,
                  trajectory=[{'role': 'tool', 'name': 'retrieve',
                               'content': 'products: name, quantity'},
                              {'role': 'tool', 'name': 'submit', 'content': 'Accepted.'}],
                  submission=NS(sql=sql or 'SELECT name FROM products',
                                response='Model answer', assumptions='', db_response=response))

    def capture(self, episode):
        return episode_receipt(episode, question='상품을 알려줘', binding=self.binding)

    def test_empty_execution_is_distinct_from_budget_acceptance(self):
        executed = self.capture(self.episode(['[]']))
        unrun = self.capture(self.episode([], statement=None))
        self.assertEqual(executed['status'], 'executed_empty')
        self.assertEqual(executed['returned_row_count'], 0)
        self.assertEqual(unrun['status'], 'accepted_not_run')
        self.assertIsNone(unrun['returned_row_count'])
        self.assertIsNone(unrun['rows'])
        self.assertEqual(unrun['cost']['status'], 'unreconciled')

    def test_records_retrieval_raw_values_and_versions_are_preserved(self):
        value = self.episode(['[{"name":"상품", "quantity":2}]'])
        first = self.capture(value)
        self.assertEqual(first['rows'], [{'name': '상품', 'quantity': 2}])
        self.assertEqual(first['status'], 'executed_rows')
        self.assertEqual(first['binding'], self.binding)
        self.assertEqual(first['retrieval_observations'][0]['content'],
                         'products: name, quantity')
        self.assertEqual(first['native']['submission']['db_response']['result'],
                         value.submission.db_response.result)
        second = self.capture(value)
        self.assertEqual(first['native_sha256'], second['native_sha256'])
        value.trajectory[0]['content'] = 'different'
        self.assertNotEqual(first['native_sha256'], self.capture(value)['native_sha256'])
        self.assertEqual(first['retrieval_observations'][0]['content'], 'products: name, quantity')

    def test_unknown_shapes_never_become_empty_source(self):
        for payload, statement in (([], 'SELECT 1'), (['not json'], 'SELECT 1'),
                                   (['{}'], 'SELECT 1'), (None, 'SELECT 1'),
                                   (['[]'], None), (['[1]'], 'SELECT 1')):
            with self.subTest(payload=payload, statement=statement):
                value = self.capture(self.episode(payload, statement=statement))
                self.assertEqual(value['status'], 'execution_unverified')
                self.assertIsNone(value['returned_row_count'])

    def test_error_correction_and_truncated_response_are_retained(self):
        error = self.capture(self.episode(None, error='database refused'))
        self.assertEqual(error['status'], 'execution_failed')
        self.assertEqual(error['native']['submission']['db_response']['error'], 'database refused')
        correction = self.capture(self.episode(['[]'], correction='SELECT replacement'))
        self.assertEqual(correction['status'], 'execution_unverified')
        limited = self.capture(self.episode(['[{"name":"one"}]'], sliced=True))
        self.assertTrue(limited['native']['submission']['db_response']['sliced'])
        self.assertEqual(limited['returned_row_count'], 1)

    def test_catalog_and_unfinished_are_not_executed(self):
        information = NS(reason='submitted', tool_calls=1, trajectory=[], prediction=None,
                         submission=NS(sql='', response='Catalog description', assumptions='',
                                       db_response=None))
        self.assertEqual(self.capture(information)['status'], 'catalog_answer')
        information.submission = None
        information.reason = 'budget_exhausted'
        value = self.capture(information)
        self.assertEqual(value['status'], 'unfinished')
        self.assertIsNone(value['answer'])
        self.assertEqual(value['native']['reason'], 'budget_exhausted')

    def test_invalid_bindings_unknown_pins_and_predictions_fail_explicitly(self):
        for key, value in (('revision', True), ('source_sha256', 'invalid')):
            binding = deepcopy(self.binding); binding[key] = value
            with self.assertRaises(ValueError):
                episode_receipt(self.episode(['[]']), question='q', binding=binding)
        with self.assertRaises(ValueError):
            episode_receipt(self.episode(['[]']), question='q', binding=self.binding,
                            upstream_commit='unknown')
        value = self.episode(['[]']); value.prediction = NS()
        with self.assertRaises(ValueError):
            self.capture(value)
