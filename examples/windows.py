"""Run from the repository root with python -m examples.windows.

This hand-authored lesson is intentionally separate from the daily feed.
No user history, network access, model, or paid credentials are required.
"""
from paperdetour import core

QUESTION = {
    "id": "windows",
    "lane": "learn",
    "question": "两扇窗长得一样，凭什么说它们在两张照片中是同一扇？",
    "direct": "image registration",
    "problem": "local feature matching",
    "mechanism": "consistent offset across landmark pairs",
}
PAPERS = [
    ("survey", "Image registration methods: a survey",
     "https://www.sciencedirect.com/science/article/abs/pii/S0262885603001379",
     "feature matching and geometric transformation"),
    ("sift", "Distinctive Image Features from Scale-Invariant Keypoints",
     "https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf",
     "local descriptor matching across views"),
    ("superglue", "SuperGlue: Learning Feature Matching With Graph Neural Networks",
     "https://openaccess.thecvf.com/content_CVPR_2020/papers/Sarlin_SuperGlue_Learning_Feature_Matching_With_Graph_Neural_Networks_CVPR_2020_paper.pdf",
     "matching based on context and rejecting unmatched points"),
    ("shazam", "An Industrial-Strength Audio Search Algorithm",
     "https://labrosa.ee.columbia.edu/~dpwe/papers/Wang03-shazam.pdf",
     "pairs of spectral peaks vote for a consistent time offset"),
]


def run():
    rows = core.merge([dict(id=i, title=t, url=u, mechanism=m) for i, t, u, m in PAPERS])
    bank = core.questions([QUESTION])
    cases = [
        ("title / direct", False, False),
        ("title / expanded", True, False),
        ("title + manual notes / expanded", True, True),
    ]
    for label, expand, notes in cases:
        found = core.retrieve(rows, bank, expand=expand, use_structure=notes)
        print(label, [p["id"] for p in found])


if __name__ == "__main__":
    run()
