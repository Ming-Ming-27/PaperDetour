"""Merge independent search results before any reader feedback is consulted."""
from collections import Counter

from . import core, dense, venues

# A plain, mechanism-independent BM25 channel. Kept separate for ablations.
BROAD = ("medical imaging radiology mri ct radiography ultrasound image synthesis report generation "
         "longitudinal registration diffeomorphic lesion treatment response survival analysis anatomical "
         "biomarker reconstruction computed tomography progression segmentation vision language multimodal "
         "visual grounding benchmark evaluation agent agents dataset interoperability harmonization clinical "
         "data representation learning external validation hallucination world model reasoning video generation "
         "flow matching domain generalization scientific discovery")


def routes(topics):
    # Parallel public topic searches, with a second vocabulary for tasks that
    # shouldn't have to mention an imaging modality or a proposed mechanism.
    extra = {
        'registration': 'dense visual correspondence',
        'response': 'imaging survival prediction',
        'synthesis': 'image generation diffusion',
        'validation': 'medical imaging dataset',
        'vlm': 'vision language models',
        'agents': 'multimodal agents',
    }
    return [dict(id=t['id'], direct=t['query'], problem=extra.get(t['id'], ''), mechanism='')
            for t in topics]


def _rr(values, rows, minimum=0):
    """Normalized reciprocal rank. Use only positive matches."""
    order = sorted((i for i, v in enumerate(values) if v > minimum),
                   key=lambda i: (-values[i], rows[i]["id"]))
    return {i: 21 / (21 + r) for r, i in enumerate(order)}


def _path(row, topic):
    routes = {tuple(p.split('/')) for p in row["paths"]}
    return sorted((a, c) for a, b, c in (r for r in routes if len(r) == 3)
                  if b == topic["id"])


def rank(rows, topics, *, encoder=None, previous=(), use_seeds=True, use_venues=True, broad=BROAD):
    """Weighted reciprocal rank fusion. Relative weights are engineering defaults."""
    if not rows:
        return [], None
    docs = [p['title'] + ' ' + p['abstract'] for p in rows]
    index = core.BM25(docs)
    wide_scores = index.score(broad)
    general = _rr(wide_scores,rows)
    peak = max(wide_scores) or 1.
    weights = [venues.match(p) if use_venues else '' for p in rows]
    embeddings, vectors = (dense.similarities(encoder, docs, topics)
                           if encoder is not None else (None, None))
    candidates = [[] for p in rows]
    general_terms = set(core.tokens(broad))
    for j, t in enumerate(topics):
        terms = set(core.tokens(t['terms']))
        query = t['query']
        words = set(core.tokens(query))
        lex = index.score(t['terms'] + ' ' + query)
        direct = index.score(query)
        seed = index.score(t["source"]) if use_seeds else [0]*len(rows)
        ranks = [_rr(a, rows) for a in (lex, direct, seed)]
        if encoder is not None:
            sem = _rr(embeddings[j], rows)
            near = _rr(embeddings[j+len(topics)], rows) if use_seeds else {}
        for i, p in enumerate(rows):
            paths = _path(p, t)
            similar = [a for a, route in paths if route in ('similar','cites')] if use_seeds else []
            matched = words.intersection(index.docs[i])
            coverage = len(matched)/max(1, len(words))
            count = len(terms.intersection(index.docs[i]))
            # One common word or venue prestige alone cannot authorize a topic.
            lexical = len(matched) >= 2 or count >= 2
            sr = sem.get(i,0) if encoder is not None else 0
            nr = near.get(i,0) if encoder is not None else 0
            if not (lexical or similar or (sr >= .55 and nr >= .38) or
                    (sr >= .65 and count) or (len(rows)==1 and matched)):
                continue
            wide, exact, anchor = (r.get(i,0) for r in ranks)
            base = .42*wide*min(1, count/3) + .35*exact*coverage + .12*anchor
            score = base + .30*sr + .16*nr + (.13 if similar else 0)
            if weights[i] and (lexical or similar):
                score += .09
            why = []
            if paths:
                for provider, route in paths:
                    if route in ("direct","problem"):
                        used = next(row[route] for row in routes([t]))
                        if used:
                            why.append(provider + " 检索词 · " + used)
            if lexical:
                matched_words = sorted(matched | (set(core.tokens(t['terms'])) & index.docs[i].keys()))
                if matched_words:
                    why.append("BM25 命中 " + "、".join(matched_words[:5]))
            if sr >= .45:
                why.append("E5 主题近邻 · " + t['topic'])
            if nr >= .45 or (anchor >= .6 and lexical):
                label = "E5 题意相近" if nr >= .45 else "题名词重合"
                why.append(label + " · " + t["source"])
            for provider, route in paths:
                if use_seeds and route in ('similar','cites'):
                    why.append(provider + (" 施引文献" if route=='cites' else " 相似文献") + " · " + t["source"])
            if weights[i]:
                why.append("重点来源 · "+p["venue"])
            if any(s.endswith('/venues/venue') for s in p["paths"]):
                why.append("由来源独立扫描发现")
            candidates[i].append(dict(q=t['id'], route="direct", gain=round(score,7),
                                      why=why or ["主题相关，需核对原文"]))
    ranked = []
    for i,(p,hits) in enumerate(zip(rows,candidates)):
        if not hits:
            if i not in general or len(general_terms.intersection(index.docs[i]))<2:
                continue
            # Keep direct field hits even if no curated question fits.
            hits=[dict(q='general',route='direct',gain=0.,why=['BM25 领域词命中，未匹配具体问题'])]
        hits.sort(key=lambda h:-h["gain"])
        score = hits[0]["gain"] + sum(h["gain"] for h in hits[1:3])*.06
        if broad:
            global_score = .65 * wide_scores[i]/peak + .35 * general.get(i,0)
            score = .70 * global_score + .30 * score
            if i in general and hits[0]["q"] != "general":
                hits[0]["why"].append("综合领域 BM25 · 第 " + str(round(21/general[i]-20)) + " 位")
        if previous and set(p["merged_ids"]).intersection(previous):
            score *= .35
        ranked.append(dict(p,hits=hits,score=round(score,7),vector_index=i))
    return sorted(ranked,key=lambda p:(-p["score"],p["id"])),vectors


def shortlist(ranked, topics, budget=40):
    # Cover only strong top matches. Do not allocate a seat to every conjecture.
    ids=set()
    chosen=[]
    for t in topics:
        best=next((p for p in ranked if p['hits'][0]['q']==t['id'] and
                   p['score']>=.25 and p['id'] not in ids),None)
        if best and len(chosen)<budget:
            chosen.append(best)
            ids.add(best["id"])
    chosen += [p for p in ranked if p['id'] not in ids][:max(0,budget-len(chosen))]
    return sorted(chosen,key=lambda p:(-p['score'],p['id']))


def select(pool, topics, vectors=None, limit=20):
    """Lane coverage plus maximal marginal relevance on this batch."""
    by_id = {t['id']: t for t in topics}
    by_id['general'] = dict(id='general',lane='wander',question='综合领域词命中，尚未归入具体研究问题')
    work=[]
    # Diversify within the retained set. Do not remove a strong paper from
    # the final set simply because its topic has already received one slot.
    retained = list(pool[:limit])
    def lane(p):
        return by_id[p['hits'][0]['q']]['lane']
    if limit >= len(core.LANES):
        for name in core.LANES:
            if any(lane(p)==name for p in retained):
                continue
            first = next((p for p in pool[limit:] if lane(p)==name and
                          p['hits'][0]['q']!='general' and p["hits"][0]["gain"]>=.25),None)
            if first:
                n=Counter(map(lane,retained))
                pos=next((i for i in range(len(retained)-1,-1,-1) if n[lane(retained[i])]>1),None)
                if pos is not None:
                    retained[pos]=first
    for p in retained:
        hit=p["hits"][0]
        t=by_id[hit["q"]]
        work.append(dict(p, question=t["question"], lane=t["lane"], match=t['id'],
                         matches=hit["why"], novelty_penalty=0.))
    seen=Counter()
    chosen=[]
    while work and len(chosen)<limit:
        wanted=next((l for l in core.LANES if not any(p["lane"]==l for p in chosen)
                     and any(p["lane"]==l for p in work)),None)
        eligible=[p for p in work if not wanted or p["lane"]==wanted]
        best=max(eligible,key=lambda p:p["score"]/(1+.28*seen[p["match"]])-p["novelty_penalty"])
        work.remove(best)
        seen[best["match"]]+=1
        chosen.append(best)
        for p in work:
            if vectors is not None:
                similarity=float(vectors[p["vector_index"]] @ vectors[best["vector_index"]])
                overlap=max(0.,min(1.,(similarity-.82)/.18))
            else:
                a,b=map(lambda v:set(core.tokens(v["title"])),(p,best))
                overlap=len(a&b)/max(1,len(a|b))
            p["novelty_penalty"]=max(p["novelty_penalty"],.25*overlap)
    return chosen
