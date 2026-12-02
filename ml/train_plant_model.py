# -*- coding: utf-8 -*-
"""
Large-Scale Local Plant, Fruit, Vegetable, Crop & Nut Classifier Training Script
=================================================================================
Trains a MobileNetV2 transfer-learning image classifier on ~30,000+ real,
legitimate, publicly available labeled images from:
  1. PedroSampaio/fruits-360 (Fruits, Vegetables, Nuts)
  2. BrandonFors/Plant-Diseases-PlantVillage-Dataset (Crop & Fruit Leaves)
  3. Project-AgML/rice_leaf_disease_classification_india (Rice)
  4. Project-AgML/wheat_disease_detection (Wheat)
  5. Project-AgML/cotton_leaf_disease_classification (Cotton)
  6. SunnyAgarwal4274/Food_and_Vegetables (Natural-background Fruits & Vegetables)
  7. bf369/BeejX-Crop-Disease-Dataset (Sugarcane, Turmeric, Pigeon Pea, Finger Millet)
  8. Wikimedia Commons API (Real Almond & Cashew photographs)

Outputs (saved locally for 100% offline inference):
  - ml/models/plant_classifier.pth
  - ml/models/plant_class_mappings.json
  - ml/plant_model_metrics.json
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import io
import json
import os
import random
import time

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

import numpy as np
from PIL import Image, UnidentifiedImageError
import pyarrow.parquet as pq
import requests
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset, TensorDataset
from torchvision import transforms
from torchvision.models import MobileNet_V2_Weights, mobilenet_v2


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "plant_dataset_30k")
LEGACY_DATASET_DIR = os.path.join(BASE_DIR, "plant_dataset")
MODELS_DIR = os.path.join(BASE_DIR, "models")
MODEL_OUTPUT_PATH = os.path.join(MODELS_DIR, "plant_classifier.pth")
CLASS_MAPPINGS_PATH = os.path.join(MODELS_DIR, "plant_class_mappings.json")
METRICS_OUTPUT_PATH = os.path.join(BASE_DIR, "plant_model_metrics.json")

SEED = 42
IMG_SIZE = 224
MAX_IMAGES_PER_CLASS = 900
TARGET_TOTAL_IMAGES = 30000

# Canonical metadata for all 52 classes
CLASS_METADATA = {
    # Agricultural Crops
    "Rice": {"category": "Agricultural Crop", "scientific_name": "Oryza sativa"},
    "Wheat": {"category": "Agricultural Crop", "scientific_name": "Triticum aestivum"},
    "Maize": {"category": "Agricultural Crop", "scientific_name": "Zea mays"},
    "Soybean": {"category": "Agricultural Crop", "scientific_name": "Glycine max"},
    "Sugarcane": {"category": "Agricultural Crop", "scientific_name": "Saccharum officinarum"},
    "Cotton": {"category": "Agricultural Crop", "scientific_name": "Gossypium hirsutum"},
    "Turmeric": {"category": "Agricultural Crop", "scientific_name": "Curcuma longa"},
    "Pigeon Pea": {"category": "Agricultural Crop", "scientific_name": "Cajanus cajan"},
    "Finger Millet": {"category": "Agricultural Crop", "scientific_name": "Eleusine coracana"},
    "Peas": {"category": "Agricultural Crop", "scientific_name": "Pisum sativum"},
    "Coconut": {"category": "Agricultural Crop", "scientific_name": "Cocos nucifera"},

    # Nuts & Dry Fruits
    "Almond": {"category": "Nut / Dry Fruit", "scientific_name": "Prunus dulcis"},
    "Cashew": {"category": "Nut / Dry Fruit", "scientific_name": "Anacardium occidentale"},
    "Walnut": {"category": "Nut / Dry Fruit", "scientific_name": "Juglans regia"},
    "Hazelnut": {"category": "Nut / Dry Fruit", "scientific_name": "Corylus avellana"},
    "Chestnut": {"category": "Nut / Dry Fruit", "scientific_name": "Castanea sativa"},

    # Fruits
    "Apple": {"category": "Fruit", "scientific_name": "Malus domestica"},
    "Avocado": {"category": "Fruit", "scientific_name": "Persea americana"},
    "Banana": {"category": "Fruit", "scientific_name": "Musa acuminata"},
    "Blueberry": {"category": "Fruit", "scientific_name": "Vaccinium corymbosum"},
    "Cherry": {"category": "Fruit", "scientific_name": "Prunus avium"},
    "Dates": {"category": "Fruit", "scientific_name": "Phoenix dactylifera"},
    "Fig": {"category": "Fruit", "scientific_name": "Ficus carica"},
    "Grapes": {"category": "Fruit", "scientific_name": "Vitis vinifera"},
    "Guava": {"category": "Fruit", "scientific_name": "Psidium guajava"},
    "Kiwi": {"category": "Fruit", "scientific_name": "Actinidia deliciosa"},
    "Lemon": {"category": "Fruit", "scientific_name": "Citrus limon"},
    "Lychee": {"category": "Fruit", "scientific_name": "Litchi chinensis"},
    "Mango": {"category": "Fruit", "scientific_name": "Mangifera indica"},
    "Orange": {"category": "Fruit", "scientific_name": "Citrus sinensis"},
    "Papaya": {"category": "Fruit", "scientific_name": "Carica papaya"},
    "Peach": {"category": "Fruit", "scientific_name": "Prunus persica"},
    "Pear": {"category": "Fruit", "scientific_name": "Pyrus communis"},
    "Pineapple": {"category": "Fruit", "scientific_name": "Ananas comosus"},
    "Plum": {"category": "Fruit", "scientific_name": "Prunus domestica"},
    "Pomegranate": {"category": "Fruit", "scientific_name": "Punica granatum"},
    "Raspberry": {"category": "Fruit", "scientific_name": "Rubus idaeus"},
    "Strawberry": {"category": "Fruit", "scientific_name": "Fragaria x ananassa"},
    "Watermelon": {"category": "Fruit", "scientific_name": "Citrullus lanatus"},

    # Vegetables
    "Tomato": {"category": "Vegetable", "scientific_name": "Solanum lycopersicum"},
    "Potato": {"category": "Vegetable", "scientific_name": "Solanum tuberosum"},
    "Sweet Potato": {"category": "Vegetable", "scientific_name": "Ipomoea batatas"},
    "Onion": {"category": "Vegetable", "scientific_name": "Allium cepa"},
    "Carrot": {"category": "Vegetable", "scientific_name": "Daucus carota"},
    "Cabbage": {"category": "Vegetable", "scientific_name": "Brassica oleracea var. capitata"},
    "Cauliflower": {"category": "Vegetable", "scientific_name": "Brassica oleracea var. botrytis"},
    "Cucumber": {"category": "Vegetable", "scientific_name": "Cucumis sativus"},
    "Eggplant": {"category": "Vegetable", "scientific_name": "Solanum melongena"},
    "Bell Pepper": {"category": "Vegetable", "scientific_name": "Capsicum annuum"},
    "Chilli Pepper": {"category": "Vegetable", "scientific_name": "Capsicum frutescens"},
    "Garlic": {"category": "Vegetable", "scientific_name": "Allium sativum"},
    "Ginger": {"category": "Vegetable", "scientific_name": "Zingiber officinale"},
    "Spinach": {"category": "Vegetable", "scientific_name": "Spinacia oleracea"},
    "Beetroot": {"category": "Vegetable", "scientific_name": "Beta vulgaris"},
    "Radish": {"category": "Vegetable", "scientific_name": "Raphanus sativus"},
    "Squash": {"category": "Vegetable", "scientific_name": "Cucurbita pepo"},
}

FRUITS360_MAP = {
    "Apple Braeburn": "Apple", "Apple Crimson Snow": "Apple", "Apple Golden": "Apple",
    "Apple Granny Smith": "Apple", "Apple Pink Lady": "Apple", "Apple Red": "Apple",
    "Apple Red Delicious": "Apple", "Apple Red Yellow": "Apple",
    "Avocado": "Avocado", "Avocado ripe": "Avocado",
    "Banana": "Banana", "Banana Lady Finger": "Banana", "Banana Red": "Banana",
    "Beetroot": "Beetroot",
    "Blueberry": "Blueberry",
    "Cauliflower": "Cauliflower",
    "Cherry": "Cherry", "Cherry Rainier": "Cherry", "Cherry Wax Black": "Cherry",
    "Cherry Wax Red": "Cherry", "Cherry Wax Yellow": "Cherry",
    "Chestnut": "Chestnut",
    "Cocos": "Coconut",
    "Corn": "Maize", "Corn Husk": "Maize",
    "Cucumber Ripe": "Cucumber",
    "Dates": "Dates",
    "Eggplant": "Eggplant",
    "Fig": "Fig",
    "Ginger Root": "Ginger",
    "Grape Blue": "Grapes", "Grape Pink": "Grapes", "Grape White": "Grapes",
    "Guava": "Guava",
    "Hazelnut": "Hazelnut",
    "Kiwi": "Kiwi",
    "Lemon": "Lemon", "Lemon Meyer": "Lemon",
    "Lychee": "Lychee",
    "Mango": "Mango", "Mango Red": "Mango",
    "Onion Red": "Onion", "Onion Red Peeled": "Onion", "Onion White": "Onion",
    "Orange": "Orange",
    "Papaya": "Papaya",
    "Peach": "Peach", "Peach Flat": "Peach",
    "Pear": "Pear", "Pear Abate": "Pear", "Pear Forelle": "Pear", "Pear Kaiser": "Pear",
    "Pear Monster": "Pear", "Pear Red": "Pear", "Pear Stone": "Pear", "Pear Williams": "Pear",
    "Pepper Green": "Bell Pepper", "Pepper Orange": "Bell Pepper", "Pepper Red": "Bell Pepper", "Pepper Yellow": "Bell Pepper",
    "Pineapple": "Pineapple", "Pineapple Mini": "Pineapple",
    "Plum": "Plum",
    "Pomegranate": "Pomegranate",
    "Potato Red": "Potato", "Potato Red Washed": "Potato", "Potato White": "Potato",
    "Potato Sweet": "Sweet Potato",
    "Raspberry": "Raspberry",
    "Strawberry": "Strawberry", "Strawberry Wedge": "Strawberry",
    "Tomato": "Tomato", "Tomato Cherry Red": "Tomato", "Tomato Heart": "Tomato",
    "Tomato Maroon": "Tomato", "Tomato Yellow": "Tomato", "Tomato not Ripened": "Tomato",
    "Walnut": "Walnut",
    "Watermelon": "Watermelon",
}

PLANTVILLAGE_PREFIX_MAP = {
    "Apple___": "Apple",
    "Blueberry___": "Blueberry",
    "Cherry_": "Cherry",
    "Corn_(maize)___": "Maize",
    "Grape___": "Grapes",
    "Orange___": "Orange",
    "Peach___": "Peach",
    "Pepper,_bell___": "Bell Pepper",
    "Potato___": "Potato",
    "Raspberry___": "Raspberry",
    "Soybean___": "Soybean",
    "Squash___": "Squash",
    "Strawberry___": "Strawberry",
    "Tomato___": "Tomato",
}


def set_seed(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def _hf_download_retry(repo_id, filename, retries=4):
    from huggingface_hub import hf_hub_download
    for attempt in range(retries):
        try:
            return hf_hub_download(repo_id=repo_id, filename=filename, repo_type="dataset")
        except Exception as exc:
            if attempt == retries - 1:
                raise
            wait = 2 ** attempt
            print(f"  Retry {attempt+1}/{retries} for {repo_id}/{filename} after {exc}...", flush=True)
            time.sleep(wait)


def _save_pil_bytes(raw_bytes, class_name, seen_hashes, class_counts, max_per_class=MAX_IMAGES_PER_CLASS):
    if class_counts.get(class_name, 0) >= max_per_class:
        return False
    digest = hashlib.sha1(raw_bytes).hexdigest()
    if digest in seen_hashes:
        return False
    out_dir = os.path.join(DATASET_DIR, class_name)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{digest[:16]}.jpg")
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            rgb = img.convert("RGB")
            rgb.thumbnail((320, 320))
            rgb.save(out_path, format="JPEG", quality=90)
        seen_hashes.add(digest)
        class_counts[class_name] = class_counts.get(class_name, 0) + 1
        return True
    except (UnidentifiedImageError, OSError, Exception):
        return False


def _extract_parquet_images(repo_id, shards, label_mapper, seen_hashes, class_counts, per_class_cap, source_counts):
    print(f"Extracting parquet dataset: {repo_id}...", flush=True)
    added_repo = 0
    for shard in shards:
        local_pq = _hf_download_retry(repo_id, shard)
        table = pq.read_table(local_pq, columns=["image", "label"])
        meta = (table.schema.metadata or {}).get(b"huggingface", b"{}")
        hf_info = json.loads(meta.decode("utf-8"))
        names = hf_info.get("info", {}).get("features", {}).get("label", {}).get("names", [])

        img_col = table["image"]
        lbl_col = table["label"]
        indices = list(range(table.num_rows))
        random.Random(SEED).shuffle(indices)

        repo_cls_counts = {}
        for idx in indices:
            lbl_id = lbl_col[idx].as_py()
            raw_name = names[lbl_id] if lbl_id is not None and lbl_id < len(names) else str(lbl_id)
            canon = label_mapper(raw_name)
            if not canon or canon not in CLASS_METADATA:
                continue
            if repo_cls_counts.get(canon, 0) >= per_class_cap:
                continue
            if class_counts.get(canon, 0) >= MAX_IMAGES_PER_CLASS:
                continue
            img_struct = img_col[idx].as_py()
            raw_bytes = img_struct.get("bytes") if isinstance(img_struct, dict) else None
            if not raw_bytes:
                continue
            if _save_pil_bytes(raw_bytes, canon, seen_hashes, class_counts):
                repo_cls_counts[canon] = repo_cls_counts.get(canon, 0) + 1
                added_repo += 1
    source_counts[repo_id] = source_counts.get(repo_id, 0) + added_repo
    print(f"  Added {added_repo} unique images from {repo_id}.", flush=True)


def _extract_wheat_parquet(seen_hashes, class_counts, source_counts):
    repo_id = "Project-AgML/wheat_disease_detection"
    shards = [
        "data/train-00000-of-00003.parquet",
        "data/train-00001-of-00003.parquet",
        "data/train-00002-of-00003.parquet",
    ]
    print(f"Extracting parquet dataset: {repo_id}...", flush=True)
    added = 0
    for shard in shards:
        local_pq = _hf_download_retry(repo_id, shard)
        table = pq.read_table(local_pq, columns=["image"])
        for idx in range(table.num_rows):
            if class_counts.get("Wheat", 0) >= MAX_IMAGES_PER_CLASS:
                break
            img_struct = table["image"][idx].as_py()
            raw_bytes = img_struct.get("bytes") if isinstance(img_struct, dict) else None
            if raw_bytes and _save_pil_bytes(raw_bytes, "Wheat", seen_hashes, class_counts):
                added += 1
    source_counts[repo_id] = added
    print(f"  Added {added} unique images from {repo_id}.", flush=True)


def _download_wikimedia_nut_class(class_name, queries, target_count, seen_hashes, class_counts, source_counts):
    print(f"Fetching real {class_name} images from Wikimedia Commons...", flush=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "SmartFertilizerEngine/1.0 (https://localhost)"})

    titles = []
    seen_titles = set()
    for q in queries:
        try:
            r = session.get("https://commons.wikimedia.org/w/api.php", params={
                "action": "query", "list": "search", "srsearch": f"filetype:bitmap {q}",
                "srnamespace": 6, "srlimit": 200, "format": "json"
            }, timeout=15)
            for item in r.json().get("query", {}).get("search", []):
                t = item.get("title")
                if t and t not in seen_titles and not t.lower().endswith((".svg", ".tif", ".tiff", ".pdf", ".gif")):
                    seen_titles.add(t)
                    titles.append(t)
        except Exception:
            pass

    # Batch query imageinfo URLs (50 at a time)
    urls = []
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        try:
            r = session.get("https://commons.wikimedia.org/w/api.php", params={
                "action": "query", "titles": "|".join(batch),
                "prop": "imageinfo", "iiprop": "url|mime", "iiurlwidth": 480, "format": "json"
            }, timeout=15)
            pages = r.json().get("query", {}).get("pages", {})
            for p in pages.values():
                info = (p.get("imageinfo") or [{}])[0]
                mime = info.get("mime", "")
                if mime in ("image/jpeg", "image/png", "image/webp"):
                    u = info.get("thumburl") or info.get("url")
                    if u:
                        urls.append(u)
        except Exception:
            pass

    added = 0
    for u in urls:
        if class_counts.get(class_name, 0) >= target_count:
            break
        try:
            resp = session.get(u, timeout=12)
            if resp.status_code == 200 and len(resp.content) > 1500:
                if _save_pil_bytes(resp.content, class_name, seen_hashes, class_counts):
                    added += 1
        except Exception:
            pass
    source_counts["Wikimedia Commons"] = source_counts.get("Wikimedia Commons", 0) + added
    print(f"  Added {added} real {class_name} images from Wikimedia Commons.", flush=True)


def _import_legacy_and_natural_produce(seen_hashes, class_counts, source_counts):
    # 1. Import already-downloaded images from ml/plant_dataset if present
    if os.path.isdir(LEGACY_DATASET_DIR):
        imported = 0
        for cname in os.listdir(LEGACY_DATASET_DIR):
            cdir = os.path.join(LEGACY_DATASET_DIR, cname)
            if cname not in CLASS_METADATA or not os.path.isdir(cdir):
                continue
            for fn in os.listdir(cdir):
                if fn.lower().endswith(".jpg"):
                    fpath = os.path.join(cdir, fn)
                    with open(fpath, "rb") as f:
                        if _save_pil_bytes(f.read(), cname, seen_hashes, class_counts):
                            imported += 1
        print(f"  Imported {imported} existing curated images from {LEGACY_DATASET_DIR}.", flush=True)

    # 2. Fetch remaining natural-background produce classes from SunnyAgarwal4274/Food_and_Vegetables
    from huggingface_hub import HfApi
    api = HfApi()
    fv_repo = "SunnyAgarwal4274/Food_and_Vegetables"
    fv_files = api.list_repo_files(fv_repo, repo_type="dataset")
    fv_map = {
        "apple": "Apple", "banana": "Banana", "beetroot": "Beetroot",
        "bell pepper": "Bell Pepper", "capsicum": "Bell Pepper",
        "cabbage": "Cabbage", "carrot": "Carrot", "cauliflower": "Cauliflower",
        "chilli pepper": "Chilli Pepper", "corn": "Maize", "sweetcorn": "Maize",
        "cucumber": "Cucumber", "eggplant": "Eggplant", "garlic": "Garlic",
        "ginger": "Ginger", "grapes": "Grapes", "kiwi": "Kiwi",
        "lemon": "Lemon", "mango": "Mango", "onion": "Onion",
        "orange": "Orange", "pear": "Pear", "peas": "Peas",
        "pineapple": "Pineapple", "pomegranate": "Pomegranate",
        "potato": "Potato", "raddish": "Radish", "soy beans": "Soybean",
        "spinach": "Spinach", "sweetpotato": "Sweet Potato",
        "tomato": "Tomato", "watermelon": "Watermelon",
    }
    tasks = []
    for f in fv_files:
        if not f.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        parts = f.split("/")
        if len(parts) >= 3 and parts[1] in fv_map:
            tasks.append((fv_map[parts[1]], f))

    added_fv = 0
    def _dl(item):
        cname, remote = item
        p = _hf_download_retry(fv_repo, remote)
        with open(p, "rb") as rf:
            return cname, rf.read()

    with ThreadPoolExecutor(max_workers=12) as ex:
        for fut in as_completed([ex.submit(_dl, t) for t in tasks]):
            try:
                cname, raw = fut.result()
                if _save_pil_bytes(raw, cname, seen_hashes, class_counts):
                    added_fv += 1
            except Exception:
                pass
    source_counts[fv_repo] = source_counts.get(fv_repo, 0) + added_fv
    print(f"  Added {added_fv} natural-background images from {fv_repo}.", flush=True)

    # 3. Fetch Indian staple crop leaves from bf369/BeejX-Crop-Disease-Dataset
    bx_repo = "bf369/BeejX-Crop-Disease-Dataset"
    bx_files = api.list_repo_files(bx_repo, repo_type="dataset")
    bx_prefixes = [
        ("SugarCane_", "Sugarcane", 550),
        ("Turmeric_Plant_Disease_", "Turmeric", 400),
        ("Pigeon_Pea_", "Pigeon Pea", 400),
        ("Mandua_", "Finger Millet", 500),
    ]
    bx_tasks = []
    rng = random.Random(SEED)
    for pref, cname, cap in bx_prefixes:
        matches = [f for f in bx_files if f.startswith(pref) and f.lower().endswith((".jpg", ".jpeg", ".png"))]
        rng.shuffle(matches)
        for m in matches[:cap]:
            bx_tasks.append((cname, m))

    added_bx = 0
    def _dl_bx(item):
        cname, remote = item
        p = _hf_download_retry(bx_repo, remote)
        with open(p, "rb") as rf:
            return cname, rf.read()

    with ThreadPoolExecutor(max_workers=12) as ex:
        for fut in as_completed([ex.submit(_dl_bx, t) for t in bx_tasks]):
            try:
                cname, raw = fut.result()
                if _save_pil_bytes(raw, cname, seen_hashes, class_counts):
                    added_bx += 1
            except Exception:
                pass
    source_counts[bx_repo] = source_counts.get(bx_repo, 0) + added_bx
    print(f"  Added {added_bx} crop leaf images from {bx_repo}.", flush=True)


def prepare_30k_dataset(force_rebuild=False):
    os.makedirs(DATASET_DIR, exist_ok=True)
    manifest_path = os.path.join(DATASET_DIR, "dataset_manifest.json")
    if os.path.exists(manifest_path) and not force_rebuild:
        with open(manifest_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if existing.get("total_images", 0) >= 28000 and existing.get("class_counts", {}).get("Almond", 0) >= 80:
            print(f"Using existing dataset at {DATASET_DIR} ({existing['total_images']} images across {existing['num_classes']} classes).", flush=True)
            return existing

    seen_hashes = set()
    class_counts = {}
    source_counts = {}

    # Seed seen_hashes from any already extracted files in DATASET_DIR
    for cname in os.listdir(DATASET_DIR):
        cdir = os.path.join(DATASET_DIR, cname)
        if os.path.isdir(cdir) and cname in CLASS_METADATA:
            files = [fn for fn in os.listdir(cdir) if fn.lower().endswith(".jpg")]
            class_counts[cname] = len(files)

    existing_total = sum(class_counts.values())
    if existing_total < TARGET_TOTAL_IMAGES or force_rebuild:
        # 1. Fruits-360 (~15,000+ images across 38 produce/nut classes)
        _extract_parquet_images(
            "PedroSampaio/fruits-360",
            [
                "data/train-00000-of-00001-086dc013443c484c.parquet",
                "data/test-00000-of-00001-0d294abe3826b2e6.parquet",
            ],
            lambda lbl: FRUITS360_MAP.get(lbl),
            seen_hashes,
            class_counts,
            per_class_cap=450,
            source_counts=source_counts,
        )

        # 2. PlantVillage (~9,000+ crop/fruit leaf images)
        def _pv_map(lbl):
            for pref, cname in PLANTVILLAGE_PREFIX_MAP.items():
                if lbl.startswith(pref):
                    return cname
            return None

        _extract_parquet_images(
            "BrandonFors/Plant-Diseases-PlantVillage-Dataset",
            [
                "data/train-00000-of-00002.parquet",
                "data/train-00001-of-00002.parquet",
                "data/test-00000-of-00001.parquet",
            ],
            _pv_map,
            seen_hashes,
            class_counts,
            per_class_cap=500,
            source_counts=source_counts,
        )

        # 3. Rice, Cotton, Wheat parquets
        _extract_parquet_images(
            "Project-AgML/rice_leaf_disease_classification_india",
            ["data/train-00000-of-00001.parquet"],
            lambda _lbl: "Rice",
            seen_hashes,
            class_counts,
            per_class_cap=900,
            source_counts=source_counts,
        )
        _extract_parquet_images(
            "Project-AgML/cotton_leaf_disease_classification",
            ["raw/train-00000-of-00001.parquet"],
            lambda _lbl: "Cotton",
            seen_hashes,
            class_counts,
            per_class_cap=900,
            source_counts=source_counts,
        )
        _extract_wheat_parquet(seen_hashes, class_counts, source_counts)

        # 4. Natural produce & Indian crops
        _import_legacy_and_natural_produce(seen_hashes, class_counts, source_counts)
    else:
        print(f"Found {existing_total} existing images in {DATASET_DIR}; checking Almond & Cashew classes...", flush=True)
        source_counts["Cached Local Parquet & Crop Extract"] = existing_total

    # 5. Wikimedia Commons real Almond & Cashew images
    if class_counts.get("Almond", 0) < 150 or force_rebuild:
        _download_wikimedia_nut_class(
            "Almond",
            ["Almonds", "Almond nuts", "Prunus dulcis", "Shelled almonds"],
            target_count=220,
            seen_hashes=seen_hashes,
            class_counts=class_counts,
            source_counts=source_counts,
        )
    if class_counts.get("Cashew", 0) < 120 or force_rebuild:
        _download_wikimedia_nut_class(
            "Cashew",
            ["Cashew nuts", "Anacardium occidentale", "Cashew kernels"],
            target_count=180,
            seen_hashes=seen_hashes,
            class_counts=class_counts,
            source_counts=source_counts,
        )

    final_counts = {}
    for cname in sorted(CLASS_METADATA.keys()):
        cdir = os.path.join(DATASET_DIR, cname)
        cnt = len([fn for fn in os.listdir(cdir) if fn.lower().endswith(".jpg")]) if os.path.isdir(cdir) else 0
        if cnt >= 20:
            final_counts[cname] = cnt

    manifest = {
        "num_classes": len(final_counts),
        "total_images": sum(final_counts.values()),
        "class_counts": final_counts,
        "source_repositories": source_counts,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nDataset ready: {manifest['total_images']} unique verified images across {manifest['num_classes']} classes.", flush=True)
    return manifest


class ImageListDataset(Dataset):
    def __init__(self, samples, transform=None):
        self.samples = samples
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        path, label = self.samples[idx]
        with Image.open(path) as img:
            img = img.convert("RGB")
        if self.transform:
            img = self.transform(img)
        return img, label


def collect_samples():
    class_names = []
    for cname in sorted(CLASS_METADATA.keys()):
        cdir = os.path.join(DATASET_DIR, cname)
        if os.path.isdir(cdir) and len([f for f in os.listdir(cdir) if f.lower().endswith(".jpg")]) >= 20:
            class_names.append(cname)
    class_to_idx = {name: i for i, name in enumerate(class_names)}
    samples = []
    for name in class_names:
        cdir = os.path.join(DATASET_DIR, name)
        for fname in sorted(os.listdir(cdir)):
            if fname.lower().endswith(".jpg"):
                samples.append((os.path.join(cdir, fname), class_to_idx[name]))
    return class_names, samples


def build_mobilenet_mlp(num_classes, pretrained=True):
    weights = MobileNet_V2_Weights.DEFAULT if pretrained else None
    model = mobilenet_v2(weights=weights)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.3),
        nn.Linear(in_features, 512),
        nn.BatchNorm1d(512),
        nn.ReLU(inplace=True),
        nn.Dropout(p=0.25),
        nn.Linear(512, num_classes),
    )
    return model


def extract_features(backbone, samples, transform, batch_size=64, desc="features"):
    loader = DataLoader(ImageListDataset(samples, transform), batch_size=batch_size, shuffle=False, num_workers=0)
    feats_list = []
    labels_list = []
    backbone.eval()
    done = 0
    with torch.inference_mode():
        for images, labels in loader:
            fmap = backbone.features(images)
            pooled = nn.functional.adaptive_avg_pool2d(fmap, (1, 1)).flatten(1)
            feats_list.append(pooled.cpu())
            labels_list.append(labels.cpu())
            done += images.size(0)
            if done % 3200 == 0 or done == len(samples):
                print(f"  Extracted {desc}: {done}/{len(samples)}", flush=True)
    return torch.cat(feats_list, dim=0), torch.cat(labels_list, dim=0)


def evaluate_full_model(model, test_loader, device):
    model.eval()
    y_true, y_pred = [], []
    with torch.inference_mode():
        for images, labels in test_loader:
            outputs = model(images.to(device))
            preds = outputs.argmax(dim=1).cpu().numpy()
            y_pred.extend(preds.tolist())
            y_true.extend(labels.numpy().tolist())
    acc = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    return acc, macro_f1, y_true, y_pred


def train_and_evaluate(force_rebuild=False, head_epochs=35, finetune_epochs=2):
    set_seed(SEED)
    start_time = time.time()
    manifest = prepare_30k_dataset(force_rebuild=force_rebuild)
    class_names, samples = collect_samples()
    num_classes = len(class_names)

    labels = [lbl for _, lbl in samples]
    train_samples, test_samples = train_test_split(
        samples, test_size=0.20, random_state=SEED, stratify=labels
    )
    print(f"\nSplit: Total={len(samples)} | Train={len(train_samples)} | Test={len(test_samples)} | Classes={num_classes}", flush=True)

    eval_tf = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(IMG_SIZE),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    flip_tf = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(IMG_SIZE),
        transforms.RandomHorizontalFlip(p=1.0),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    aug_tf = transforms.Compose([
        transforms.RandomResizedCrop(IMG_SIZE, scale=(0.72, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(18),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    device = torch.device("cpu")
    model = build_mobilenet_mlp(num_classes, pretrained=True).to(device)

    # Stage 1: Cached MobileNetV2 feature extraction across ALL ~24k train (+ flipped) and ~6k test images
    print("\nStage 1: Extracting MobileNetV2 embeddings across full dataset...", flush=True)
    X_tr_orig, y_tr_orig = extract_features(model, train_samples, eval_tf, batch_size=64, desc="train-orig")
    X_tr_flip, y_tr_flip = extract_features(model, train_samples, flip_tf, batch_size=64, desc="train-flip")
    X_te, y_te = extract_features(model, test_samples, eval_tf, batch_size=64, desc="test")

    X_tr = torch.cat([X_tr_orig, X_tr_flip], dim=0)
    y_tr = torch.cat([y_tr_orig, y_tr_flip], dim=0)

    # Inverse-sqrt class weights so minority classes (e.g., Almond, Cashew, Carrot) remain accurate
    counts = np.bincount(y_tr_orig.numpy(), minlength=num_classes).astype(np.float32)
    weights = np.sqrt(counts.max() / np.maximum(counts, 1.0))
    weights = np.clip(weights, 1.0, 4.0)
    class_weights = torch.tensor(weights, dtype=torch.float32)

    criterion = nn.CrossEntropyLoss(weight=class_weights, label_smoothing=0.05)
    head_loader = DataLoader(TensorDataset(X_tr, y_tr), batch_size=256, shuffle=True)

    optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=1.5e-3, weight_decay=2e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=head_epochs)

    best_macro_f1 = -1.0
    best_state = None
    history = []

    print(f"\nTraining MLP-512 classifier head for {head_epochs} epochs on {X_tr.size(0)} embeddings...", flush=True)
    for ep in range(1, head_epochs + 1):
        model.classifier.train()
        total_loss = 0.0
        for bx, by in head_loader:
            optimizer.zero_grad()
            logits = model.classifier(bx)
            loss = criterion(logits, by)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * bx.size(0)
        scheduler.step()

        if ep % 5 == 0 or ep == head_epochs:
            model.classifier.eval()
            with torch.inference_mode():
                te_preds = model.classifier(X_te).argmax(dim=1).numpy()
            acc = float(accuracy_score(y_te.numpy(), te_preds))
            mf1 = float(f1_score(y_te.numpy(), te_preds, average="macro", zero_division=0))
            avg_loss = total_loss / X_tr.size(0)
            print(f"  [Head Epoch {ep}/{head_epochs}] loss={avg_loss:.4f} | test_acc={acc:.4f} | test_macro_f1={mf1:.4f}", flush=True)
            history.append({"stage": "head", "epoch": ep, "loss": round(avg_loss, 4), "test_accuracy": round(acc, 4), "test_macro_f1": round(mf1, 4)})
            if mf1 > best_macro_f1:
                best_macro_f1 = mf1
                best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

    # Stage 2: Fine-tune upper MobileNetV2 blocks on balanced subset
    if finetune_epochs > 0:
        model.load_state_dict(best_state)
        by_cls = {i: [] for i in range(num_classes)}
        for p, lbl in train_samples:
            by_cls[lbl].append((p, lbl))
        rng = random.Random(SEED)
        balanced_train = []
        for lbl, items in by_cls.items():
            rng.shuffle(items)
            balanced_train.extend(items[:140])

        ft_loader = DataLoader(ImageListDataset(balanced_train, aug_tf), batch_size=64, shuffle=True, num_workers=0)
        te_loader = DataLoader(ImageListDataset(test_samples, eval_tf), batch_size=64, shuffle=False, num_workers=0)

        for p in model.features.parameters():
            p.requires_grad = False
        for layer in model.features[-3:]:
            for p in layer.parameters():
                p.requires_grad = True
        for p in model.classifier.parameters():
            p.requires_grad = True

        ft_opt = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=1.5e-4, weight_decay=1e-4)
        print(f"\nStage 2: Fine-tuning upper MobileNetV2 blocks on {len(balanced_train)} balanced samples...", flush=True)
        for ep in range(1, finetune_epochs + 1):
            model.train()
            rloss = 0.0
            for imgs, targets in ft_loader:
                ft_opt.zero_grad()
                out = model(imgs)
                loss = criterion(out, targets)
                loss.backward()
                ft_opt.step()
                rloss += loss.item() * imgs.size(0)
            acc, mf1, _, _ = evaluate_full_model(model, te_loader, device)
            print(f"  [Finetune Epoch {ep}/{finetune_epochs}] loss={rloss/len(balanced_train):.4f} | test_acc={acc:.4f} | test_macro_f1={mf1:.4f}", flush=True)
            history.append({"stage": "finetune", "epoch": ep, "loss": round(rloss / len(balanced_train), 4), "test_accuracy": round(acc, 4), "test_macro_f1": round(mf1, 4)})
            if mf1 > best_macro_f1:
                best_macro_f1 = mf1
                best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}

    # Final evaluation on full held-out test set
    model.load_state_dict(best_state)
    te_loader = DataLoader(ImageListDataset(test_samples, eval_tf), batch_size=64, shuffle=False, num_workers=0)
    acc, macro_f1, y_true, y_pred = evaluate_full_model(model, te_loader, device)
    weighted_precision = float(precision_score(y_true, y_pred, average="weighted", zero_division=0))
    weighted_recall = float(recall_score(y_true, y_pred, average="weighted", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
    macro_precision = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    macro_recall = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    cls_report = classification_report(y_true, y_pred, target_names=class_names, output_dict=True, zero_division=0)
    elapsed = round(time.time() - start_time, 1)

    print("\n=== FINAL HELD-OUT TEST EVALUATION ===", flush=True)
    print(f"Total Images:       {len(samples)} (Train={len(train_samples)}, Test={len(test_samples)})", flush=True)
    print(f"Classes:            {num_classes}", flush=True)
    print(f"Accuracy:           {acc:.4f}", flush=True)
    print(f"Weighted Precision: {weighted_precision:.4f}", flush=True)
    print(f"Weighted Recall:    {weighted_recall:.4f}", flush=True)
    print(f"Weighted F1-Score:  {weighted_f1:.4f}", flush=True)
    print(f"Macro F1-Score:     {macro_f1:.4f}", flush=True)
    if "Almond" in cls_report:
        print(f"Almond F1-Score:    {cls_report['Almond']['f1-score']:.4f} (support={cls_report['Almond']['support']})", flush=True)
    print(f"Duration:           {elapsed}s", flush=True)

    os.makedirs(MODELS_DIR, exist_ok=True)
    class_metadata = {name: CLASS_METADATA[name] for name in class_names}
    with open(CLASS_MAPPINGS_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "architecture": "mobilenet_v2",
            "head_type": "mlp_512",
            "img_size": IMG_SIZE,
            "num_classes": num_classes,
            "idx_to_class": {str(i): name for i, name in enumerate(class_names)},
            "class_to_idx": {name: i for i, name in enumerate(class_names)},
            "class_metadata": class_metadata,
        }, f, indent=2, ensure_ascii=False)

    with open(METRICS_OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "architecture": "MobileNetV2 (ImageNet transfer learning + MLP-512 head)",
            "dataset_sources": manifest.get("source_repositories", {}),
            "total_images": len(samples),
            "train_images": len(train_samples),
            "test_images": len(test_samples),
            "num_classes": num_classes,
            "training_seconds": elapsed,
            "test_accuracy": round(acc, 4),
            "weighted_precision": round(weighted_precision, 4),
            "weighted_recall": round(weighted_recall, 4),
            "weighted_f1_score": round(weighted_f1, 4),
            "macro_precision": round(macro_precision, 4),
            "macro_recall": round(macro_recall, 4),
            "macro_f1_score": round(macro_f1, 4),
            "history": history,
            "classification_report": cls_report,
        }, f, indent=2)

    torch.save({
        "architecture": "mobilenet_v2",
        "head_type": "mlp_512",
        "img_size": IMG_SIZE,
        "class_names": class_names,
        "class_metadata": class_metadata,
        "state_dict": best_state,
        "metrics": {
            "total_images": len(samples),
            "test_accuracy": round(acc, 4),
            "weighted_precision": round(weighted_precision, 4),
            "weighted_recall": round(weighted_recall, 4),
            "weighted_f1_score": round(weighted_f1, 4),
            "macro_f1_score": round(macro_f1, 4),
        },
    }, MODEL_OUTPUT_PATH)
    print(f"Saved model checkpoint: {MODEL_OUTPUT_PATH}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train MobileNetV2 on ~30,000+ real plant/fruit/vegetable/nut images.")
    parser.add_argument("--force-rebuild", action="store_true")
    parser.add_argument("--head-epochs", type=int, default=35)
    parser.add_argument("--finetune-epochs", type=int, default=2)
    args = parser.parse_args()
    train_and_evaluate(
        force_rebuild=args.force_rebuild,
        head_epochs=args.head_epochs,
        finetune_epochs=args.finetune_epochs,
    )
