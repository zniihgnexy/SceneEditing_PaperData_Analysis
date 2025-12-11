# Dataset & Benchmark Cleaning Summary

## Overview

Generated final production-ready tables for datasets and benchmarks from papers published 2023-2025.

## Statistics

### Datasets
- **Original entries**: 653
- **Final valid entries**: 534
- **Invalid entries removed**: 51
- **Merges performed**: 36

### Benchmarks
- **Original entries**: 1,323
- **Final valid entries**: 1123
- **Invalid entries removed**: 62
- **Merges performed**: 47

---

## Top 20 Datasets by Count

402. **ScanNet** - 37 occurrences (Merged from: 3D-LLM (ScanNet subset); Nr3D (both based on ScanNetV2); ScanNet; ScanNet v2; ScanNetV2 and 1 more)
409. **ScanRefer** - 21 occurrences
479. **VQA v2** - 12 occurrences (Merged from: 3DMV-VQA; Augmented OK-VQA; OK-VQA; RSVQA-LR (Remote Sensing VQA - Low Resolution); SpatialVLM synthetic spatial VQA dataset (10M images, 2B QA pairs) and 5 more)
254. **Matterport3D** - 11 occurrences (Merged from: Matterport3D; Matterport3D (MP3D))
282. **Nr3D** - 11 occurrences
408. **ScanQA** - 11 occurrences
59. **COCO** - 10 occurrences (Merged from: COCO; COCO (COCOCap-val2017); COCO (used for in-distribution label set); COCO 2017; MS COCO and 3 more)
255. **Matterport3D (HM3D)** - 9 occurrences (Merged from: HM3D; HM3D (Habitat-Matterport 3D Dataset); Habitat-Matterport 3D (HM3D))
178. **ImageNet** - 8 occurrences (Merged from: Guided diffusion (ImageNet conditional) generated images; ImageNet; ImageNet (pre-training); ImageNet (pretrained weights); ImageNet (used for backbone pretraining))
133. **GQA** - 7 occurrences (Merged from: GQA; GQA (validation set))
492. **Visual Genome** - 7 occurrences (Merged from: Visual Genome; Visual Genome (VG); Visual Genome (VG-150))
291. **Objaverse** - 6 occurrences (Merged from: Objaverse; Objaverse (Objaverse-LVIS subset); Objaverse (subset annotated by Holodeck))
350. **REVERIE** - 6 occurrences
380. **S3DIS** - 6 occurrences
405. **ScanNet200** - 6 occurrences (Merged from: ScanNet (ScanNet200 / ScanNet validation); ScanNet200)
10. **3DSSG** - 5 occurrences (Merged from: 3DSSG; 3DSSG (RIO10 RIO10 subset))
20. **AI2-THOR** - 5 occurrences (Merged from: AI2-THOR; AI2-THOR (iTHOR) scenes; AI2Thor; ONTOTHOR (ontology for AI2Thor))
202. **LAION-2B** - 5 occurrences (Merged from: LAION-2B; LAION-2B (pretraining dataset for OpenCLIP ViT-B/16); Laion2B-en)
531. **nuScenes** - 5 occurrences
434. **Sr3D** - 5 occurrences

---

## Top 20 Benchmarks by Count

782. **SPL** - 36 occurrences (Merged from: 7:1:2 train/val/test split (following [18]); 80/20 chronological train/test split; 8:1:1 train/validation/test split protocol; Average Displacement Error (ADE); Best-of-20 displacement error and 26 more)
877. **Success Rate (SR)** - 27 occurrences (Merged from: 6-DoF grasp detection — simulation grasping success rate (MuJoCo); 6-DoF physical robotic grasping — success rate (Kinova arm + Intel RealSense); Evaluation metrics/protocols: overall task success rate (reported e.g., 98.78%), primitive/recognition accuracy (e.g., 97.75% shape recognition, 100% corrosion/alignment), pose estimation error (<0.5 mm), RPSN sampling success rate and average sampling attempts, planning success rate comparisons (e.g., >95.7%); Evaluation metrics: Success Rate (SR); Evaluation metrics: success rate/correctness, efficiency (number of search rounds), stability/robustness (repeatability over trials) and 14 more)
154. **CIDEr** - 15 occurrences (Merged from: 3D dense captioning / captioning (CIDEr; 3D question answering (ScanQA: CIDEr, Exact Match); CIDEr; CIDEr metric; CIDEr@IoU (e.g., CIDEr@0.5) and 2 more)
85. **Accuracy** - 13 occurrences (Merged from: Accuracy; Accuracy (ACC); Accuracy (selecting target bounding box among proposals))
130. **BLEU-4** - 13 occurrences (Merged from: BLEU; BLEU-4; BLEU-4 (B-4); Evaluation metrics: BLEU; Image Captioning - BLEU@4 and 4 more)
331. **F1** - 13 occurrences (Merged from: Downstream anomaly detection task (evaluated with F1-score); F1; F1 (avg over IoU thresholds 0.3/0.5/0.7/0.9); F1 score; F1-score and 4 more)
482. **LPIPS** - 10 occurrences (Merged from: Identity-preservation metrics: LPIPS; LPIPS; LPIPS (Learned Perceptual Image Patch Similarity); LPIPS (perceptual image distance used in MRC); LPIPS (perceptual similarity))
497. **METEOR** - 10 occurrences
732. **Recall** - 9 occurrences
52. **3D semantic segmentation** - 8 occurrences (Merged from: 3D semantic segmentation; 3D semantic segmentation (S3DIS Area 5); 3D semantic segmentation (ScanNet close-set); 3D semantic segmentation (evaluated with per-class IoU on SemanticKITTI); 3D semantic segmentation (label-free/zero-shot 3D semantic segmentation) and 2 more)
674. **Precision** - 7 occurrences
21. **3D Visual Grounding** - 6 occurrences (Merged from: 3D Visual Grounding; 3D Visual Grounding (Regular VG); 3D Visual Grounding (ScanRefer, Multi3DRefer); 3D Visual Grounding (evaluations on the ScanRefer and Nr3D/Sr3D benchmarks))
631. **PSNR** - 6 occurrences (Merged from: Evaluation metrics: PSNR; Novel View Synthesis (evaluation metrics: PSNR; Overlapping PSNR; PSNR; Peak Signal-to-Noise Ratio (PSNR) and 1 more)
615. **Open-vocabulary 3D semantic segmentation** - 5 occurrences (Merged from: Open-vocabulary 3D semantic segmentation; Open-vocabulary 3D semantic segmentation (ScanNet extended with NYU-40); Open-vocabulary 3D semantic segmentation (ScanNet200); Open-vocabulary 3D semantic segmentation (evaluated with hIoU, mIoU))
785. **SSIM** - 5 occurrences (Merged from: D-SSIM; SSIM)
713. **REVERIE** - 4 occurrences (Merged from: REVERIE; REVERIE (remote object grounding VLN); REVERIE (single-goal high-level VLN / Remote Grounding))
719. **ROUGE** - 4 occurrences
881. **System Usability Scale** - 4 occurrences
6. **3D Dense Captioning** - 3 occurrences (Merged from: 3D Dense Captioning; 3D Dense Captioning (Scan2Cap))
31. **3D instance segmentation** - 3 occurrences (Merged from: 3D instance segmentation; 3D instance segmentation (open-world))

---

## Major Merges Performed

### Datasets

**ScanNet** (total: 37)
  - Merged from: 3D-LLM (ScanNet subset), Nr3D (both based on ScanNetV2), ScanNet, ScanNet v2, ScanNetV2 and 1 more

**VQA v2** (total: 12)
  - Merged from: 3DMV-VQA, Augmented OK-VQA, OK-VQA, RSVQA-LR (Remote Sensing VQA - Low Resolution), SpatialVLM synthetic spatial VQA dataset (10M images, 2B QA pairs) and 5 more

**Matterport3D** (total: 11)
  - Merged from: Matterport3D, Matterport3D (MP3D)

**COCO** (total: 10)
  - Merged from: COCO, COCO (COCOCap-val2017), COCO (used for in-distribution label set), COCO 2017, MS COCO and 3 more

**Matterport3D (HM3D)** (total: 9)
  - Merged from: HM3D, HM3D (Habitat-Matterport 3D Dataset), Habitat-Matterport 3D (HM3D)

**ImageNet** (total: 8)
  - Merged from: Guided diffusion (ImageNet conditional) generated images, ImageNet, ImageNet (pre-training), ImageNet (pretrained weights), ImageNet (used for backbone pretraining)

**GQA** (total: 7)
  - Merged from: GQA, GQA (validation set)

**Visual Genome** (total: 7)
  - Merged from: Visual Genome, Visual Genome (VG), Visual Genome (VG-150)

**Objaverse** (total: 6)
  - Merged from: Objaverse, Objaverse (Objaverse-LVIS subset), Objaverse (subset annotated by Holodeck)

**ScanNet200** (total: 6)
  - Merged from: ScanNet (ScanNet200 / ScanNet validation), ScanNet200

**3DSSG** (total: 5)
  - Merged from: 3DSSG, 3DSSG (RIO10 RIO10 subset)

**AI2-THOR** (total: 5)
  - Merged from: AI2-THOR, AI2-THOR (iTHOR) scenes, AI2Thor, ONTOTHOR (ontology for AI2Thor)

**LAION-2B** (total: 5)
  - Merged from: LAION-2B, LAION-2B (pretraining dataset for OpenCLIP ViT-B/16), Laion2B-en

**NYU Depth V2** (total: 4)
  - Merged from: NYU Depth Dataset, NYU Depth V2

**Open Images** (total: 4)
  - Merged from: Open Images, Open Images (annotations from OpenVINO), Open Images V6, Open Images V7

### Benchmarks

**SPL** (total: 36)
  - Merged from: 7:1:2 train/val/test split (following [18]), 80/20 chronological train/test split, 8:1:1 train/validation/test split protocol, Average Displacement Error (ADE), Best-of-20 displacement error and 26 more

**Success Rate (SR)** (total: 27)
  - Merged from: 6-DoF grasp detection — simulation grasping success rate (MuJoCo), 6-DoF physical robotic grasping — success rate (Kinova arm + Intel RealSense), Evaluation metrics/protocols: overall task success rate (reported e.g., 98.78%), primitive/recognition accuracy (e.g., 97.75% shape recognition, 100% corrosion/alignment), pose estimation error (<0.5 mm), RPSN sampling success rate and average sampling attempts, planning success rate comparisons (e.g., >95.7%), Evaluation metrics: Success Rate (SR), Evaluation metrics: success rate/correctness, efficiency (number of search rounds), stability/robustness (repeatability over trials) and 14 more

**CIDEr** (total: 15)
  - Merged from: 3D dense captioning / captioning (CIDEr, 3D question answering (ScanQA: CIDEr, Exact Match), CIDEr, CIDEr metric, CIDEr@IoU (e.g., CIDEr@0.5) and 2 more

**Accuracy** (total: 13)
  - Merged from: Accuracy, Accuracy (ACC), Accuracy (selecting target bounding box among proposals)

**BLEU-4** (total: 13)
  - Merged from: BLEU, BLEU-4, BLEU-4 (B-4), Evaluation metrics: BLEU, Image Captioning - BLEU@4 and 4 more

**F1** (total: 13)
  - Merged from: Downstream anomaly detection task (evaluated with F1-score), F1, F1 (avg over IoU thresholds 0.3/0.5/0.7/0.9), F1 score, F1-score and 4 more

**LPIPS** (total: 10)
  - Merged from: Identity-preservation metrics: LPIPS, LPIPS, LPIPS (Learned Perceptual Image Patch Similarity), LPIPS (perceptual image distance used in MRC), LPIPS (perceptual similarity)

**3D semantic segmentation** (total: 8)
  - Merged from: 3D semantic segmentation, 3D semantic segmentation (S3DIS Area 5), 3D semantic segmentation (ScanNet close-set), 3D semantic segmentation (evaluated with per-class IoU on SemanticKITTI), 3D semantic segmentation (label-free/zero-shot 3D semantic segmentation) and 2 more

**3D Visual Grounding** (total: 6)
  - Merged from: 3D Visual Grounding, 3D Visual Grounding (Regular VG), 3D Visual Grounding (ScanRefer, Multi3DRefer), 3D Visual Grounding (evaluations on the ScanRefer and Nr3D/Sr3D benchmarks)

**PSNR** (total: 6)
  - Merged from: Evaluation metrics: PSNR, Novel View Synthesis (evaluation metrics: PSNR, Overlapping PSNR, PSNR, Peak Signal-to-Noise Ratio (PSNR) and 1 more

**Open-vocabulary 3D semantic segmentation** (total: 5)
  - Merged from: Open-vocabulary 3D semantic segmentation, Open-vocabulary 3D semantic segmentation (ScanNet extended with NYU-40), Open-vocabulary 3D semantic segmentation (ScanNet200), Open-vocabulary 3D semantic segmentation (evaluated with hIoU, mIoU)

**SSIM** (total: 5)
  - Merged from: D-SSIM, SSIM

**REVERIE** (total: 4)
  - Merged from: REVERIE, REVERIE (remote object grounding VLN), REVERIE (single-goal high-level VLN / Remote Grounding)

**3D Dense Captioning** (total: 3)
  - Merged from: 3D Dense Captioning, 3D Dense Captioning (Scan2Cap)

**3D Visual Question Answering** (total: 3)
  - Merged from: 3D Visual Question Answering (3D VQA), 3D Visual Question Answering (3D-VQA, ScanQA benchmark), 3D Visual Question Answering (ScanQA)

---

## Removed Invalid Entries

### Datasets (51 removed)

- `garden` (count: 4) - Invalid single word
- `sofa` (count: 4) - Invalid single word
- `wolf` (count: 4) - Invalid single word
- `"Large Office")` (count: 1) - Orphaned closing paren
- `"WebColor" style dataset derived from Klarna snapshots)` (count: 1) - Orphaned closing paren
- `10 sampled for user study)` (count: 1) - Orphaned closing paren
- `19hz)` (count: 1) - Orphaned closing paren
- `260 training images for 13 classes, test set of 5 images per class)` (count: 1) - Orphaned closing paren
- `30-object dataset` (count: 1) - Generic description
- `389,565 image-instruction pairs including short captions, long captions, image-to-JSON, and image-based QA)` (count: 1) - Orphaned closing paren
- `40-object dataset` (count: 1) - Generic description
- `50 generated scene-shot sequences evaluated against pre-designed storyboards` (count: 1) - Generic description
- `50-object dataset` (count: 1) - Generic description
- `500 user FAQs and answers)` (count: 1) - Orphaned closing paren
- `54 examples across 3 environments)` (count: 1) - Orphaned closing paren
- `60-object dataset` (count: 1) - Generic description
- `70-object dataset` (count: 1) - Generic description
- `80:20 train-test split)` (count: 1) - Orphaned closing paren
- `Airplane` (count: 1) - Invalid single word
- `Benevolence` (count: 1) - Invalid single word

*...and 31 more*

### Benchmarks (62 removed)

- `Abstract)` (count: 1) - Orphaned closing paren
- `Acc@0.5 IoU)` (count: 1) - Orphaned closing paren
- `accuracy)` (count: 1) - Orphaned closing paren
- `Aesthetic Score)` (count: 1) - Orphaned closing paren
- `angular error)` (count: 1) - Orphaned closing paren
- `annotation-free setting)` (count: 1) - Orphaned closing paren
- `AP70)` (count: 1) - Orphaned closing paren
- `Audio Quality scored by professional evaluators / MOS)` (count: 1) - Orphaned closing paren
- `BLEU-4, ROUGE, METEOR, CIDEr)` (count: 1) - Orphaned closing paren
- `C-V)` (count: 1) - Orphaned closing paren
- `ChatGPT)` (count: 1) - Orphaned closing paren
- `Coherence)` (count: 1) - Orphaned closing paren
- `comparison` (count: 1) - Invalid single word
- `counting` (count: 1) - Invalid single word
- `Custom evaluation protocol: Accuracy (weight 0.4)` (count: 1) - Custom/author-specific dataset
- `Custom perceived realism questionnaire` (count: 1) - Custom/author-specific dataset
- `Custom post-study questionnaire (5-point Likert)` (count: 1) - Custom/author-specific dataset
- `Custom simulated robotic task benchmark (clear / abstract / creative prompts)` (count: 1) - Custom/author-specific dataset
- `driver emotion recognition)` (count: 1) - Orphaned closing paren
- `error rate)` (count: 1) - Orphaned closing paren

*...and 42 more*
