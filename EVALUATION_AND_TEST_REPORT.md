# Plant Identification Dataset Sources & Documentation

The local offline plant, fruit, and vegetable classifier (`ml/models/plant_classifier.pth`) is trained using **MobileNetV2 transfer learning** (`torchvision.models.mobilenet_v2`, ImageNet-1K pretrained weights) on **real, publicly available, labeled image datasets** hosted on Hugging Face Hub.

## Public Dataset Sources

1. **Fruits and Vegetables Image Recognition Dataset**
   - Repository: `SunnyAgarwal4274/Food_and_Vegetables`
   - Usage: Common fruits and vegetables (`Apple`, `Banana`, `Beetroot`, `Bell Pepper`/`Capsicum`, `Cabbage`, `Carrot`, `Cauliflower`, `Chilli Pepper`, `Corn`/`Sweetcorn`, `Cucumber`, `Eggplant`, `Garlic`, `Ginger`, `Grapes`, `Kiwi`, `Lemon`, `Mango`, `Onion`, `Orange`, `Peas`, `Pear`, `Pineapple`, `Pomegranate`, `Potato`, `Radish`, `Soybean`, `Spinach`, `Tomato`, `Watermelon`).

2. **PlantVillage Dataset**
   - Repository: `leoho36/plant_village_dataset` (originally published by Hughes & Salathé / Penn State University)
   - Usage: Healthy plant leaf imagery for agricultural crops and fruit plants (`Apple`, `Corn (Maize)`, `Grape`, `Bell Pepper`, `Potato`, `Soybean`, `Strawberry`, `Tomato`).

3. **BeejX Crop Disease Dataset (Agricultural Crop Leaves)**
   - Repository: `bf369/BeejX-Crop-Disease-Dataset`
   - Usage: Healthy leaf imagery for regional agricultural crops (`Sugarcane`, `Turmeric`, `Pigeon Pea`, `Finger Millet / Mandua`, `Mango`, `Cucumber`).

4. **Cotton Leaves Dataset**
   - Repository: `Ashmita2000/Cotton_Leaves`
   - Usage: Cotton (`Gossypium hirsutum`) leaf imagery.

## Categories & Class Count
- **35 classes total** across three agricultural categories:
  - **Agricultural Crops (8):** `Maize`, `Soybean`, `Sugarcane`, `Cotton`, `Turmeric`, `Pigeon Pea`, `Finger Millet`, `Peas`
  - **Fruits (12):** `Apple`, `Banana`, `Mango`, `Grapes`, `Orange`, `Pineapple`, `Pomegranate`, `Watermelon`, `Lemon`, `Pear`, `Kiwi`, `Strawberry`
  - **Vegetables (15):** `Tomato`, `Potato`, `Onion`, `Carrot`, `Cabbage`, `Cauliflower`, `Cucumber`, `Eggplant`, `Bell Pepper`, `Chilli Pepper`, `Garlic`, `Ginger`, `Spinach`, `Beetroot`, `Radish`

## Data Integrity & Split
- Every downloaded image is verified using Pillow (`Image.open().convert("RGB")`) and deduplicated by SHA-1 content hash before splitting.
- Stratified 80% training / 20% held-out test split (`random_state=42`).
- Class mappings and metadata are stored in `ml/models/plant_class_mappings.json`, and full held-out evaluation metrics (Accuracy, Precision, Recall, F1-Score) are written to `ml/plant_model_metrics.json`.

## Retraining Instructions
```bash
python ml/train_plant_model.py
```
Optional flags:
- `--head-epochs 3` (classifier head warm-up epochs)
- `--finetune-epochs 6` (upper MobileNetV2 block fine-tuning epochs)
- `--batch-size 32`
- `--force-download` (re-download and rebuild `ml/plant_dataset/`)
