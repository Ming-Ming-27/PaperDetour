"""Daily retrieval regressions, no network, personal library or model download."""
import json
import unittest
from datetime import date
from unittest.mock import patch

from paperdetour import hybrid, webfeed, edition, core


class HybridTest(unittest.TestCase):
    def setUp(self):
        self.topics=webfeed.read(webfeed.EXAMPLES/'topics.json')
        self.docs=core.merge([dict(id=str(i),url=f"https://doi.org/10.1000/{i}",
                                   title=t["query"]+" study "+str(i),abstract=t["terms"])
                              for i,t in enumerate(self.topics)])

    def test_topic_routes_are_not_old_conjectures(self):
        routes=hybrid.routes(self.topics)
        self.assertEqual(len({t['id'] for t in routes}),11)
        self.assertEqual(sum(bool(t[k]) for t in routes for k in core.ROUTES),17)
        self.assertNotIn("analogical problem solving",json.dumps(routes))
        self.assertTrue(all(t["source"] and t["url"].startswith("https://") for t in self.topics))

    def test_no_automatic_seat_for_weak_single_word(self):
        rows=core.merge([dict(title="A general data point",venue="Nature"),
                         dict(title="medical image registration")])
        ranked,v=hybrid.rank(rows,self.topics)
        self.assertEqual(len(ranked),1)
        self.assertIsNone(v)

    def test_source_graph_can_retrieve_an_unfamiliar_title(self):
        rows=core.merge([dict(title="Unknown words",paths=["semanticscholar/reports/similar"])])
        ranked,_=hybrid.rank(rows,self.topics)
        self.assertEqual(ranked[0]['hits'][0]['q'],'reports')
        self.assertFalse(hybrid.rank(rows,self.topics,use_seeds=False)[0])

    def test_broad_match_can_survive_without_a_question(self):
        rows=core.merge([dict(title="Ultrasound computed tomographic findings"),dict(title="No match")])
        ranked,_=hybrid.rank(rows,self.topics)
        self.assertTrue(any(r['title'].startswith('Ultrasound') for r in ranked))

    def test_budget_lanes_and_explanations(self):
        ranked,v=hybrid.rank(self.docs,self.topics)
        picks=hybrid.select(hybrid.shortlist(ranked,self.topics),self.topics,v,10)
        self.assertEqual(set(x['lane'] for x in picks[:3]),set(core.LANES))
        self.assertEqual(len(set(x['id'] for x in picks)),10)
        self.assertTrue(all(x["matches"] for x in picks))

    def test_down_encoder_and_public_fields(self):
        def broken(*args):
            raise OSError("not available")
        issue=webfeed.assemble(date(2026,12,30),self.docs,[],self.topics,encoder=broken)
        self.assertFalse(issue['scope']['semantic'])
        issue['scope']['private']='forbidden'
        issue['scope']['topics'][0]['notes']='forbidden'
        result=edition.public_only(issue)
        self.assertNotIn('forbidden',json.dumps(result))
        self.assertTrue(result['cards'][0]['matches'])
        self.assertNotIn('abstract',result['cards'][0])

    def test_no_late_lane_override(self):
        paper=dict(id='x',title='K',lane='wander')
        edit=dict(zhTitle="编辑标题",lead="介绍",cue="问题",basis="出处",lane='learn')
        output=edition.enrich(dict(cards=[paper],scope={'version':2}),{},dict(x=edit))
        self.assertEqual(output['cards'][0]['lane'],'wander')
