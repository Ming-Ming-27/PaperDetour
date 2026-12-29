# 每日检索词表与综述依据

公开检索使用下列英文查询。中文问题由编辑根据所引综述提炼，便于理解和修订，不直接外发。词表会影响入选范围，栏目和问题的措辞不代表综述作者的推荐。

## 发给数据库的词组

每行的主查询与补充查询分开发送。Europe PMC 和 arXiv 对这批不超过三个词的查询要求各词在标题或摘要中出现。Crossref 按会议论文题录检索。另有独立的来源、相似文献和施引文献通道。

| 主题 | 主查询 | 补充查询 |
| --- | --- | --- |
| 跨模态影像表征 | `multimodal medical imaging` | `multimodal image fusion` |
| 纵向影像与病灶变化 | `longitudinal imaging lesions` | — |
| 疗效评价与生存预测 | `imaging treatment response` | `imaging survival prediction` |
| 影像报告生成与事实核查 | `radiology report generation` | — |
| 医学视觉语言模型与评测 | `medical vision language` | `vision language models` |
| 医学视觉语言模型的幻觉与报告错误 | `radiology hallucination` | `medical hallucinations` |
| 图像配准与对应关系 | `medical image registration` | `dense visual correspondence` |
| 影像生成与重建 | `medical image synthesis` | `image generation diffusion` |
| 数据集与外部验证 | `imaging external validation` | `medical imaging dataset` |
| 定量影像的重复性与再现性 | `quantitative imaging repeatability` | `imaging biomarker reproducibility` |
| 数字病理与全切片评价 | `digital pathology AI` | `whole slide pathology` |
| 智能体的工具使用与评测 | `medical agents evaluation` | `multimodal agents` |
| 数据标准与复用 | `data interoperability standards` | — |
| 通用视觉与视频生成 | `video generation consistency` | — |

## 候选池内的综合领域词

这组词交给 BM25 对题名和可用摘要打分，不作为一整段查询提交给数据库。

`medical imaging radiology mri ct radiography ultrasound image synthesis report generation longitudinal registration diffeomorphic lesion treatment response survival analysis anatomical biomarker reconstruction computed tomography progression segmentation vision language multimodal visual grounding benchmark evaluation agent agents dataset interoperability harmonization clinical data representation learning external validation hallucination world model reasoning video generation flow matching domain generalization scientific discovery`

## 每个主题的证据和排序词

分主题 BM25 和 E5 使用主查询与以下排序词。所引综述的英文题名也作为独立的匹配样本。补充查询只扩展上游候选。

### 01　跨模态影像表征

不同影像模态的哪些信息能够互补，融合后怎样评价诊断表现？

**排序词**　`medical imaging multimodal fusion representation segmentation cross modal image features anatomy lesions MRI CT PET SPECT ultrasound`

**综述**　[A comprehensive review of techniques, algorithms, advancements, challenges, and clinical applications of multi-modal medical image fusion for improved diagnosis](https://pubmed.ncbi.nlm.nih.gov/40946521/)

### 02　纵向影像与病灶变化

纵向影像比较中，既往检查怎样提供参照，研究如何评估对变化的判断？

**排序词**　`longitudinal imaging progression temporal change followup serial prior scans tracking lesion matching detection`

**综述**　[Comparative reasoning in radiology artificial intelligence: longitudinal and reference-case approaches](https://pubmed.ncbi.nlm.nih.gov/42969407/)

### 03　疗效评价与生存预测

影像组学如何预测疗效或生存结局？哪些结果已在独立人群中验证？

**排序词**　`imaging radiomics treatment response survival outcome recurrence prognosis risk stratification biomarker oncology`

**综述**　[Radiomics for the Prediction of Treatment Outcome and Survival in Patients With Colorectal Cancer: A Systematic Review](https://pubmed.ncbi.nlm.nih.gov/33349519/)

### 04　影像报告生成与事实核查

自动生成报告的有效性、安全性和工作负担分别如何评估？

**排序词**　`radiology report generation radiologist factual accuracy hallucination omission errors findings impression grounding`

**综述**　[Effectiveness, Safety, and Workflow Burden of Large Language Model-Based Medical Report Generation: Systematic Review](https://pubmed.ncbi.nlm.nih.gov/42715525/)

### 05　医学视觉语言模型与评测

回答正确时，哪些对照能检查模型是否依赖了图像？输入变化时结果是否稳定？

**排序词**　`medical radiology vision language models multimodal evaluation benchmark grounding localization image reliance robustness calibration confidence safety`

**范围综述**　[Trustworthiness Evaluation of Medical Vision-Language Models: Scoping Review and Proposed Minimum Evaluation Checklist](https://pubmed.ncbi.nlm.nih.gov/43096762/)

### 06　医学视觉语言模型的幻觉与报告错误

生成报告里有哪些事实错误，简单与复杂病例的错误情况有何不同？

**排序词**　`medical imaging vision language radiology hallucination hallucinations factual errors reporting omission findings accuracy validation complex cases`

**叙述综述**　[Vision-language models in diagnostic imaging: review of technical advances, clinical validation, and practical deployment](https://pubmed.ncbi.nlm.nih.gov/41483727/)

### 07　图像配准与对应关系

不同配准方法用什么指标衡量对应关系，怎样描述匹配的不确定性？

**排序词**　`registration correspondence alignment matching multimodal anatomical deformation deformable landmarks consistency uncertainty`

**综述**　[A survey on deep learning in medical image registration: New technologies, uncertainty, evaluation metrics, and beyond](https://pubmed.ncbi.nlm.nih.gov/39612808/)

### 08　影像生成与重建

生成和重建影像的方法如何评价图像质量和适用范围？

**排序词**　`medical imaging synthesis reconstruction generative translation diffusion flow matching consistency fidelity artifacts`

**综述**　[Diffusion models in medical imaging: A comprehensive survey](https://pubmed.ncbi.nlm.nih.gov/37295311/)

### 09　数据集与外部验证

医院、扫描仪或样本人群变化后，内部验证与外部验证之间的性能差距有多大？

**排序词**　`imaging dataset external validation multicenter prospective generalization cohort annotation reproducibility clinical utility reader study`

**系统综述**　[Assessing the generalizability of artificial intelligence in radiology: a systematic review of performance across different clinical settings](https://pubmed.ncbi.nlm.nih.gov/41377327/)

### 10　定量影像的重复性与再现性

同一条件重复测量的波动有多大？更换扫描仪或采集条件以后还能复现吗？

**排序词**　`quantitative imaging biomarkers repeatability reproducibility measurement precision variability test retest scanner protocol bias`

**综述**　[Quantitative imaging biomarkers: a review of statistical methods for technical performance assessment](https://pubmed.ncbi.nlm.nih.gov/24919831/)

### 11　数字病理与全切片评价

如何选择病例、分开开发集与验证集，并用病理参考标准评估全切片诊断表现？

**排序词**　`digital pathology computational histopathology whole slide imaging WSI diagnostic accuracy validation bias patient selection reference standard`

**系统综述与荟萃分析**　[Artificial intelligence in digital pathology: a systematic review and meta-analysis of diagnostic test accuracy](https://pubmed.ncbi.nlm.nih.gov/38704465/)

### 12　智能体的工具使用与评测

智能体接入了哪些工具，评测覆盖哪些执行环节、安全风险和实际结局？

**排序词**　`agents multimodal clinical workflows planning tools execution evaluation reliability safety validation environment benchmark trajectory`

**范围综述**　[Multimodal artificial intelligence agents in healthcare: a scoping review](https://pubmed.ncbi.nlm.nih.gov/43073317/)

### 13　数据标准与复用

不同数据标准如何互转，在跨机构交换数据时分别有哪些限制？

**排序词**　`scientific biomedical data metadata harmonization interoperability standards reuse datasets quality FAIR schema terminology`

**系统综述**　[Common data models and data standards for tabular health data: a systematic review](https://pubmed.ncbi.nlm.nih.gov/41233809/)

### 14　通用视觉与视频生成

生成视频的单帧质量和时间一致性分别如何评价？

**排序词**　`video generation world models dynamics tracking prediction temporal consistency motion identity coherence reasoning`

**综述**　[Text-to-video generators: a comprehensive survey](https://doi.org/10.1186/s40537-025-01314-3)

## 独立扫描的范围

**期刊**　Med Image Anal、Radiology、Radiol Artif Intell、IEEE Trans Med Imaging、J Nucl Med、Eur J Nucl Med Mol Imaging、Nat Biomed Eng、Nat Med、Nat Methods、NPJ Digit Med、Nat Commun、Nat Mach Intell、Nature、Science、Lancet Digit Health、NEJM AI、Nat Comput Sci、IEEE Trans Pattern Anal Mach Intell、Nat Cancer、JAMA Surg、Am J Surg、Gastroenterology

**期刊内至少命中一个词**　imaging、image、radiology、radiomics、MRI、ultrasound、deep learning、machine learning、artificial intelligence、multimodal、dataset

**会议**　ICLR、MICCAI、ECCV、CVPR、ICCV、NeurIPS、ICML、MIDL、IPMI

**会议题录先搜再核对**　Computer Vision、Medical Image Computing、Machine Learning

**arXiv 分类**　cs.CV、eess.IV、physics.med-ph

以上清单用于额外扫描和来源匹配。其他来源的论文仍可入选。相似和施引查询每天轮换四篇有 PMID 的样本文献。

改动[主题源文件](../examples/topics.json)、[匹配词](../paperdetour/hybrid.py)或[来源清单](../paperdetour/venues.py)后，运行 `python -B scripts/render_vocabulary.py` 更新此表。
