#!/usr/bin/env python3
"""Build optimized, self-contained movement animations for index.html.

Sources are restricted to licenses that permit redistribution/derivatives:
- Everkinetic via Wikimedia Commons: CC BY-SA 3.0
- CDC via Wikimedia Commons: public domain
- Danielflefil / VideoPlasty via Wikimedia Commons: CC BY-SA 4.0
- ExerciseDB V1 (AscendAPI): personal/educational non-commercial + attribution

Output is injected between MOVE_DATA markers in index.html as base64 data URIs.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "index.html"
CACHE = Path("/tmp/opencode/move-cache")
UA = "Mozilla/5.0 (compatible; EctomorphBlueprint/2.0; educational single-file page)"

SIZE = (240, 180)
PALETTE = 64
MAX_FRAMES = 6

GROUPS = {
    "ever": {
        "name": "Everkinetic · Wikimedia Commons",
        "license": "CC BY-SA 3.0",
        "licenseUrl": "https://creativecommons.org/licenses/by-sa/3.0/",
        "note": "Ilustrasi dua frame Everkinetic, diubah jadi GIF ringan.",
    },
    "cdc": {
        "name": "CDC · Wikimedia Commons",
        "license": "Public domain",
        "licenseUrl": "https://commons.wikimedia.org/wiki/Template:PD-USGov",
        "note": "Animasi CDC domain publik, diresize dan dikompres.",
    },
    "daniel": {
        "name": "Danielflefil · Wikimedia Commons",
        "license": "CC BY-SA 4.0",
        "licenseUrl": "https://creativecommons.org/licenses/by-sa/4.0/",
        "note": "GIF asli dipilih beberapa framanya, lalu dikompres.",
    },
    "video": {
        "name": "VideoPlasty · Wikimedia Commons",
        "license": "CC BY-SA 4.0",
        "licenseUrl": "https://creativecommons.org/licenses/by-sa/4.0/",
        "note": "Loop pemanasan/yoga dipilih framanya, lalu dikompres.",
    },
    "edb": {
        "name": "ExerciseDB V1 · AscendAPI",
        "license": "Non-komersial + atribusi",
        "licenseUrl": "https://oss.exercisedb.dev/docs",
        "note": "GIF 180p ExerciseDB, diresize dan dikompres. Dipakai untuk projek personal/eduikatif non-komersial.",
    },
}


def wthumb(path: str, width: int = 500) -> str:
    name = path.split("/")[-1]
    thumb_name = f"{width}px-{name}.png" if name.lower().endswith(".svg") else f"{width}px-{name}"
    return f"https://thumb.wikimedia.org/wikipedia/commons/thumb/{path}/{thumb_name}"


EVER = "https://upload.wikimedia.org/wikipedia/commons/"
EDB = "https://static.exercisedb.dev/media/"


def edb(ex_id: str) -> str:
    return EDB + ex_id + ".gif"


def edb_page(ex_id: str) -> str:
    return "https://oss.exercisedb.dev/api/v1/exercises/" + ex_id


MOVES = [
    {
        "id": "pushup", "label": "Push-up · referensi incline", "cat": "Dada", "group": "ever",
        "hint": "Animasi push-up lantai; variasi incline tidak ditampilkan di GIF.",
        "steps": ["Tangan sedikit lebih lebar dari bahu.", "Brace perut, jangan biarkan pinggang turun.", "Dorong sampai lengan penuh tanpa mengunci siku."],
        "note": "Nama kartu mengikuti aset aslinya (Push ups). Jadwal tetap memakai Push-up, dengan opsi incline bila push-up lantai masih berat.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Push_ups_1.svg", "https://commons.wikimedia.org/wiki/File:Push_ups_2.svg"],
        "frames": [wthumb("c/c1/Push_ups_1.svg"), wthumb("2/2c/Push_ups_2.svg")],
    },
    {
        "id": "incline-pushup", "label": "Incline push-up", "cat": "Dada", "group": "edb",
        "hint": "Versi paling ramah bahu: tangan di kursi/meja yang tidak bergerak.",
        "steps": ["Permukaan lebih tinggi = lebih mudah.", "Jaga garis kepala–pinggang–tumit.", "Turunkan dada ke arah tepi permukaan."],
        "note": "GIF menunjukkan versi incline dengan box; di program cukup pakai kursi stabil.",
        "pages": [edb_page("B1EVP9F")], "frames": [edb("B1EVP9F")],
    },
    {
        "id": "decline-pushup", "label": "Decline push-up", "cat": "Dada", "group": "edb",
        "hint": "Kaki dinaikkan, dada tetap depan; ini lebih berat di bahu.",
        "steps": ["Taruh kaki di permukaan stabil.", "Siku tetap ~45°, jangan melebar.", "Kalau bahu 'nyelekit', kembali ke push-up lantai."],
        "pages": [edb_page("i5cEhka")], "frames": [edb("i5cEhka")],
    },
    {
        "id": "diamond-pushup", "label": "Diamond push-up", "cat": "Dada", "group": "edb",
        "hint": "Tangan dekat, siku dekat tubuh; triceps dan dada dalam lebih kerja.",
        "steps": ["Bentuk berlian dengan ibu jari dan telunjuk.", "Turun pelan, siku menyapu sisi tubuh.", "Berhenti sebelum teknik berantakan."],
        "pages": [edb_page("soIB2rj")], "frames": [edb("soIB2rj")],
    },
    {
        "id": "slow-pushup", "label": "Push-up · referensi slow", "cat": "Dada", "group": "ever",
        "hint": "Animasi push-up standar; tempo turun 4 detik tidak terlihat di GIF.",
        "steps": ["Tangan sedikit lebih lebar dari bahu.", "Turunkan dada dengan tubuh lurus.", "Dorong naik sampai lengan penuh."],
        "note": "Nama kartu mengikuti aset aslinya (Push ups). Gerakan target Slow push-up tetap ada di jadwal; tempo mengikuti teks.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Push_ups_1.svg", "https://commons.wikimedia.org/wiki/File:Push_ups_2.svg"],
        "frames": [wthumb("c/c1/Push_ups_1.svg"), wthumb("2/2c/Push_ups_2.svg")],
    },
    {
        "id": "pushup-pyramid", "label": "Push-up · referensi pyramid", "cat": "Dada", "group": "ever",
        "hint": "Animasi satu push-up; skema 8–10–max−2 tidak dianimasikan.",
        "steps": ["Tangan sedikit lebih lebar dari bahu.", "Turunkan dada dengan tubuh lurus.", "Dorong naik sampai lengan penuh."],
        "note": "Nama kartu mengikuti aset aslinya (Push ups). Skema Push-up pyramid tetap ada di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Push_ups_1.svg", "https://commons.wikimedia.org/wiki/File:Push_ups_2.svg"],
        "frames": [wthumb("c/c1/Push_ups_1.svg"), wthumb("2/2c/Push_ups_2.svg")],
    },
    {
        "id": "scap-pushup", "label": "Scap push-up", "cat": "Bahu", "group": "edb",
        "hint": "Lengan lurus; yang bergerak hanya tulang belikat.",
        "steps": ["Posisi plank tinggi dengan lengan lurus.", "Biarkan dada turun sedikit saat bahu bergerak.", "Dorong bahu menjauh sampai dada penuh."],
        "pages": [edb_page("jV65tKx")], "frames": [edb("jV65tKx")],
    },
    {
        "id": "pike-pushup", "label": "Pike push-up", "cat": "Bahu", "group": "daniel",
        "hint": "Bentuk V terbalik, kepala turun di antara tangan.",
        "steps": ["Pinggul setinggi mungkin, kaki lurus.", "Tangan sedikit lebih lebar dari bahu.", "Turunkan mahkota kepala, bukan punggung."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Pike_Push_Ups.gif"],
        "frames": ["https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e2/Pike_Push_Ups.gif/330px-Pike_Push_Ups.gif"],
    },
    {
        "id": "wall-drill", "label": "Scapula + handstand push-up", "cat": "Bahu", "group": "edb",
        "hint": "Dua aset berurutan: retraksi bahu lalu press terbalik. Keduanya tanpa dinding.",
        "steps": ["Scapula push-up: lengan lurus, dada turun sedikit.", "Tulang belikat ditarik menjauh.", "Handstand push-up: kepala turun di antara tangan."],
        "note": "Nama kartu mengikuti aset aslinya. Wall slide + wall walk tetap ada di jadwal dan harus dilakukan di dinding.",
        "pages": [edb_page("jV65tKx"), edb_page("rQxwMxO")],
        "frames": [edb("jV65tKx"), edb("rQxwMxO")],
    },
    {
        "id": "table-row", "label": "Table row / swimmer", "cat": "Punggung", "group": "ever",
        "hint": "Tarik meja ke arah dada; dada tidak boleh menghentak.",
        "steps": ["Meja benar-benar stabil dan tidak beroda.", "Tarik pelan sampai tulang belikat menyatu.", "Turunkan dengan kontrol 2–3 detik."],
        "note": "Ilustrasi memakai body row; kalau ragu, ganti prone swimmer seperti di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Body_row_1.svg", "https://commons.wikimedia.org/wiki/File:Body_row_2.svg"],
        "frames": [wthumb("7/77/Body_row_1.svg"), wthumb("a/ab/Body_row_2.svg")],
    },
    {
        "id": "prone-ytw", "label": "Superman · referensi Y–T–W", "cat": "Bahu", "group": "ever",
        "hint": "Superman: tengkurap, tangan dan kaki terangkat bersamaan. Bukan bentuk Y/T/W.",
        "steps": ["Berbaring tengkurap, tangan lurus ke depan.", "Angkat tangan dan kaki bersamaan.", "Turunkan pelan ke lantai."],
        "note": "Nama kartu mengikuti aset aslinya (Supermans). Prone Y–T–W tetap ada di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Supermans_1.svg", "https://commons.wikimedia.org/wiki/File:Supermans_2.svg"],
        "frames": [wthumb("7/71/Supermans_1.svg"), wthumb("8/89/Supermans_2.svg")],
    },
    {
        "id": "prone-y", "label": "Superman · referensi prone Y", "cat": "Bahu", "group": "ever",
        "hint": "Superman: tangan dan kaki naik bersamaan. Prone Y hanya mengangkat tangan membentuk Y.",
        "steps": ["Berbaring tengkurap, tangan lurus ke depan.", "Angkat tangan dan kaki bersamaan.", "Turunkan pelan ke lantai."],
        "note": "Nama kartu mengikuti aset aslinya (Supermans). Prone Y raise tetap ada di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Supermans_1.svg", "https://commons.wikimedia.org/wiki/File:Supermans_2.svg"],
        "frames": [wthumb("7/71/Supermans_1.svg"), wthumb("8/89/Supermans_2.svg")],
    },
    {
        "id": "reverse-snow-angel", "label": "Superman · referensi snow angel", "cat": "Punggung", "group": "ever",
        "hint": "Superman: tangan dan kaki naik bersamaan. Snow angel menyapu tangan di lantai.",
        "steps": ["Berbaring tengkurap, tangan lurus ke depan.", "Angkat tangan dan kaki bersamaan.", "Turunkan pelan ke lantai."],
        "note": "Nama kartu mengikuti aset aslinya (Supermans). Reverse snow angel tetap ada di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Supermans_1.svg", "https://commons.wikimedia.org/wiki/File:Supermans_2.svg"],
        "frames": [wthumb("7/71/Supermans_1.svg"), wthumb("8/89/Supermans_2.svg")],
    },
    {
        "id": "plank-tap", "label": "Plank shoulder tap", "cat": "Core", "group": "edb",
        "hint": "Plank, tap bahu bergantian tanpa pinggang berputar.",
        "steps": ["Kaki lebih lebar = lebih mudah.", "Tahan napas saat menapuk bahu.", "Kalau pinggul goyah, kembali ke versi berlutut."],
        "note": "GIF menunjukkan versi berlutut; versi jadwal memakai plank penuh.",
        "pages": [edb_page("h1ezqSu")], "frames": [edb("h1ezqSu")],
    },
    {
        "id": "plank", "label": "Plank", "cat": "Core", "group": "edb",
        "hint": "Siku di bawah bahu, perut keras, pinggang tidak turun.",
        "steps": ["Tarik pusar ke arah tulang belakang.", "Rapuhkan glutes dan paha.", "Tarik napas pendek, jangan tahan terlalu lama."],
        "note": "GIF menunjukkan front plank berbeban; versi program tanpa beban.",
        "pages": [edb_page("VBAWRPG")], "frames": [edb("VBAWRPG")],
    },
    {
        "id": "side-plank", "label": "Side plank", "cat": "Core", "group": "ever",
        "hint": "Tubuh lurus menyamping, pinggul tidak jatuh.",
        "steps": ["Siku tepat di bawah bahu.", "Angkat pinggul setinggi mungkin.", "Tangan atas boleh di pinggang atau lurus."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Side_plank_1.svg", "https://commons.wikimedia.org/wiki/File:Side_plank_2.svg"],
        "frames": [wthumb("f/fb/Side_plank_1.svg"), wthumb("f/f4/Side_plank_2.svg")],
    },
    {
        "id": "dead-bug", "label": "Dead bug", "cat": "Core", "group": "edb",
        "hint": "Punggung bawah menempel lantai, tangan–kaki berlawanan turun.",
        "steps": ["Tangan lurus ke atas, lutut 90°.", "Turunkan satu tangan dan kaki seberang.", "Berhenti saat punggung mulai melengkung."],
        "pages": [edb_page("iny3m5y")], "frames": [edb("iny3m5y")],
    },
    {
        "id": "hollow-hold", "label": "Crunches · referensi hollow hold", "cat": "Core", "group": "ever",
        "hint": "Crunch dinamis: bahu terangkat berulang. Bukan hollow hold statis.",
        "steps": ["Berbaring dengan lutut tekuk.", "Angkat bahu dari lantai.", "Turunkan bahu dengan kontrol."],
        "note": "Nama kartu mengikuti aset aslinya (Crunches). Hollow hold tetap ada di jadwal dan dilakukan statis.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Crunches_1.svg", "https://commons.wikimedia.org/wiki/File:Crunches_2.svg"],
        "frames": [wthumb("1/11/Crunches_1.svg"), wthumb("9/9d/Crunches_2.svg")],
    },
    {
        "id": "squat", "label": "Squat tempo 3-1-1", "cat": "Kaki", "group": "ever",
        "hint": "Turun 3 detik, diam 1, naik 1. Tumit tetap menempel.",
        "steps": ["Duduk ke belakang seperti kursi.", "Lutut mengikuti arah jari kaki.", "Naik dengan mendorong tumit."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Squats-1.png", "https://commons.wikimedia.org/wiki/File:Squats-2.png"],
        "frames": [wthumb("5/5d/Squats-1.png"), wthumb("6/6f/Squats-2.png")],
    },
    {
        "id": "sumo-squat", "label": "Sumo squat", "cat": "Kaki", "group": "ever",
        "hint": "Kaki lebar, jari kaki sedikit keluar, siku di dalam lutut.",
        "steps": ["Kaki lebih lebar dari bahu.", "Turunkan pinggul sampai paha hampir sejajar.", "Dorong tumit dan glutes saat naik."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Wide-stance-squat-1.gif", "https://commons.wikimedia.org/wiki/File:Wide-stance-squat-2.gif"],
        "frames": [EVER + "0/0f/Wide-stance-squat-1.gif", EVER + "f/fa/Wide-stance-squat-2.gif"],
    },
    {
        "id": "split-squat", "label": "Split squat", "cat": "Kaki", "group": "edb",
        "hint": "Satu kaki depan, satu belakang; turun lurus seperti lift.",
        "steps": ["Kursi di belakang stabil, tidak beroda.", "Tumit depan menempel lantai.", "Turunkan lutut belakang, jangan bentur lantai keras."],
        "pages": [edb_page("9E25EOx")], "frames": [edb("9E25EOx")],
    },
    {
        "id": "step-up", "label": "Step-up", "cat": "Kaki", "group": "cdc",
        "hint": "Naik ke permukaan stabil, turun 3 detik.",
        "steps": ["Taruh seluruh telapak kaki di atas.", "Dorong kaki atas, jangan tendang dari bawah.", "Turunkan pelan bergantian kaki."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Step_up-CDC_strength_training_for_older_adults.gif"],
        "frames": [EVER + "c/ca/Step_up-CDC_strength_training_for_older_adults.gif"],
    },
    {
        "id": "glute-bridge", "label": "Glute bridge", "cat": "Kaki", "group": "ever",
        "hint": "Tolak tumit, angkat pinggul sampai tubuh lurus.",
        "steps": ["Berbaring, lutut 90°, tumit dekat pinggul.", "Remas glutes di puncak.", "Turunkan pinggul pelan."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Bridging_1.svg", "https://commons.wikimedia.org/wiki/File:Bridging_2.svg"],
        "frames": [wthumb("c/cd/Bridging_1.svg"), wthumb("0/06/Bridging_2.svg")],
    },
    {
        "id": "calf-raise", "label": "Calf raise", "cat": "Kaki", "group": "ever",
        "hint": "Naik ke ujung jari kaki, tahan, lalu turun lambat.",
        "steps": ["Tumpuan bisa dinding atau kursi.", "Naik setinggi mungkin tanpa bergoyang.", "Turun 2–3 detik sampai tumit menyentuh lantai."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Calf-raises-1.png", "https://commons.wikimedia.org/wiki/File:Calf-raises-2.png"],
        "frames": [EVER + "3/30/Calf-raises-1.png", EVER + "b/bb/Calf-raises-2.png"],
    },
    {
        "id": "single-leg-calf", "label": "Single-leg calf raise", "cat": "Kaki", "group": "edb",
        "hint": "Satu kaki kerja, kaki lain ringan saja.",
        "steps": ["Pegang dinding untuk seimbang.", "Naik ke ujung jari kaki satu sisi.", "Turunkan tumit pelan, jangan jatuh."],
        "pages": [edb_page("0jp9Rlz")], "frames": [edb("0jp9Rlz")],
    },
    {
        "id": "single-leg-rdl", "label": "Single-leg RDL", "cat": "Kaki", "group": "edb",
        "hint": "Engsel di pinggang, punggung lurus, kaki belakang mengangkat.",
        "steps": ["Tumpu satu kaki, lutut sedikit tekuk.", "Condong ke depan dari pinggul.", "Kembali tegak dengan mendorong tumit."],
        "note": "GIF memakai dumbbell; di program gerakan ini tanpa beban.",
        "pages": [edb_page("gKozT8X")], "frames": [edb("gKozT8X")],
    },
    {
        "id": "bird-dog", "label": "Superman · referensi bird dog", "cat": "Core", "group": "ever",
        "hint": "Superman: tengkurap, tangan dan kaki naik bersamaan. Bird dog bergantian kiri/kanan.",
        "steps": ["Berbaring tengkurap, tangan lurus ke depan.", "Angkat tangan dan kaki bersamaan.", "Turunkan pelan ke lantai."],
        "note": "Nama kartu mengikuti aset aslinya (Supermans). Bird dog tetap ada di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Supermans_1.svg", "https://commons.wikimedia.org/wiki/File:Supermans_2.svg"],
        "frames": [wthumb("7/71/Supermans_1.svg"), wthumb("8/89/Supermans_2.svg")],
    },
    {
        "id": "cat-cow", "label": "Yoga balance loop · referensi cat–cow", "cat": "Mobilitas", "group": "video",
        "hint": "Aset aslinya adalah pose seimbang satu kaki, bukan Cat–cow.",
        "steps": ["Berdiri dengan satu kaki sebagai tumpuan.", "Angkat kaki lain dan rentangkan tangan.", "Tahan pose, lalu ganti sisi."],
        "note": "Nama kartu mengikuti deskripsi aset Commons. Cat–cow tetap ada di jadwal; ikuti hitungan di sana.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Man_Doing_Yoga_GIF_Animation_Loop.gif"],
        "frames": [EVER + "7/7e/Man_Doing_Yoga_GIF_Animation_Loop.gif"],
    },
    {
        "id": "hip-flexor-stretch", "label": "Hip flexor stretch", "cat": "Mobilitas", "group": "edb",
        "hint": "Lutut belakang di lantai, pinggul didorong ke depan.",
        "steps": ["Berlutut, satu kaki ke depan.", "Punggung tetap tegak.", "Tahan 60 detik per sisi, tarik napas pelan."],
        "note": "GIF 'world greatest stretch' dipakai sebagai referensi regangan depan pinggul/paha.",
        "pages": [edb_page("DFGXwZr")], "frames": [edb("DFGXwZr")],
    },
    {
        "id": "chest-stretch", "label": "Doorway chest stretch", "cat": "Mobilitas", "group": "cdc",
        "hint": "Lengan di kusen, tubuh maju pelan sampai dada meregang.",
        "steps": ["Siku sejajar bahu.", "Langkah kaki sedikit ke depan.", "Jangan memutar bahu atau mengangkat punggung."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Chest_stretch-CDC_strength_training_for_older_adults.gif"],
        "frames": [EVER + "4/41/Chest_stretch-CDC_strength_training_for_older_adults.gif"],
    },
    {
        "id": "child-pose", "label": "Yoga balance loop · referensi child pose", "cat": "Mobilitas", "group": "video",
        "hint": "Aset aslinya adalah pose seimbang satu kaki, bukan Child pose / Balasana.",
        "steps": ["Berdiri dengan satu kaki sebagai tumpuan.", "Angkat kaki lain dan rentangkan tangan.", "Tahan pose, lalu ganti sisi."],
        "note": "Nama kartu mengikuti deskripsi aset Commons. Child pose tetap ada di jadwal; ikuti durasi di sana.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Man_Doing_Yoga_GIF_Animation_Loop.gif"],
        "frames": [EVER + "7/7e/Man_Doing_Yoga_GIF_Animation_Loop.gif"],
    },
    {
        "id": "arm-circle", "label": "Warm-up loop · referensi arm circle", "cat": "Mobilitas", "group": "video",
        "hint": "Aset aslinya pemanasan/stretching umum, bukan lingkaran lengan yang spesifik.",
        "steps": ["Gerakkan tubuh dalam pemanasan ringan.", "Ikuti rentangan yang ditampilkan.", "Lanjut ke gerakan berikutnya tanpa jeda panjang."],
        "note": "Nama kartu mengikuti deskripsi aset Commons. Arm circle tetap ada di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Man_Doing_Warm_Up_Exercise_GIF_Animation_Loop.gif"],
        "frames": [EVER + "5/5d/Man_Doing_Warm_Up_Exercise_GIF_Animation_Loop.gif"],
    },
    {
        "id": "ankle-rock", "label": "Ankle / knee circle", "cat": "Mobilitas", "group": "ever",
        "hint": "Putar pergelangan dan lutut pelan sebelum squat.",
        "steps": ["Berdiri dengan satu kaki.", "Putar pergelangan 10 kali tiap arah.", "Lanjut ke lutut, lalu ganti kaki."],
        "pages": ["https://commons.wikimedia.org/wiki/File:Ankle_circles_1.svg", "https://commons.wikimedia.org/wiki/File:Ankle_circles_2.svg"],
        "frames": [wthumb("0/03/Ankle_circles_1.svg"), wthumb("8/87/Ankle_circles_2.svg")],
    },
    {
        "id": "hip-circle", "label": "Knee circles · referensi hip circle", "cat": "Mobilitas", "group": "ever",
        "hint": "Animasi menunjukkan lutut melingkar, bukan pinggul.",
        "steps": ["Berdiri dengan satu kaki.", "Putar lutut mengikuti arah lingkaran.", "Ganti kaki dan ulangi."],
        "note": "Nama kartu mengikuti aset aslinya (Knee circles). Hip circle tetap ada di jadwal.",
        "pages": ["https://commons.wikimedia.org/wiki/File:Knee_circles_1.svg", "https://commons.wikimedia.org/wiki/File:Knee_circles_2.svg"],
        "frames": [wthumb("3/3d/Knee_circles_1.svg"), wthumb("1/1d/Knee_circles_2.svg")],
    },
]


def fetch(url: str) -> bytes:
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    path = CACHE / key
    if not path.exists():
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = resp.read()
                path.write_bytes(data)
                time.sleep(0.8)
                break
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(5 * (attempt + 1))
    return path.read_bytes()


def on_white(frame: Image.Image) -> Image.Image:
    frame = frame.convert("RGBA")
    canvas = Image.new("RGBA", SIZE, "white")
    inner = ImageOps.contain(frame, (SIZE[0] - 16, SIZE[1] - 16), Image.Resampling.LANCZOS)
    canvas.alpha_composite(inner, ((SIZE[0] - inner.width) // 2, (SIZE[1] - inner.height) // 2))
    return canvas.convert("RGB")


def frames_for(urls: list[str]) -> list[Image.Image]:
    frames: list[Image.Image] = []
    seen: set[bytes] = set()
    for url in urls:
        raw = fetch(url)
        img = Image.open(io.BytesIO(raw))
        n = getattr(img, "n_frames", 1)
        if n == 1:
            candidates = [img.copy()]
        else:
            count = min(MAX_FRAMES, n)
            idxs = sorted({round(i * (n - 1) / max(count - 1, 1)) for i in range(count)})
            candidates = []
            for idx in idxs:
                img.seek(idx)
                candidates.append(img.copy())
        for candidate in candidates:
            rendered = on_white(candidate)
            digest = hashlib.sha1(rendered.tobytes()).digest()
            if digest not in seen:
                seen.add(digest)
                frames.append(rendered)
            if len(frames) >= MAX_FRAMES:
                return frames
    return frames


def as_png(frame: Image.Image) -> str:
    buf = io.BytesIO()
    frame.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def as_gif(frames: list[Image.Image], duration: int) -> str:
    palette = frames[0].quantize(colors=PALETTE, method=Image.Quantize.MEDIANCUT)
    pal_frames = [f.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG) for f in frames]
    buf = io.BytesIO()
    pal_frames[0].save(
        buf, format="GIF", save_all=True, append_images=pal_frames[1:],
        duration=[duration] * len(pal_frames), loop=0, optimize=True, disposal=2,
    )
    return "data:image/gif;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def build() -> dict:
    built = {}
    for move in MOVES:
        frames = frames_for(move["frames"])
        if len(frames) < 2:
            frames.append(frames[0].copy())
        duration = 900 if len(frames) == 2 else 360
        group = GROUPS[move["group"]]
        built[move["id"]] = {
            "label": move["label"],
            "cat": move["cat"],
            "hint": move["hint"],
            "steps": move["steps"],
            "note": move.get("note", ""),
            "credit": group["name"],
            "license": group["license"],
            "licenseUrl": group["licenseUrl"],
            "creditNote": group["note"],
            "pages": move["pages"],
            "anim": as_gif(frames, duration),
            "still": as_png(frames[0]),
        }
        gif_kb = len(built[move["id"]]["anim"]) * 3 // 4 // 1024
        print(f"{move['id']:22} {len(frames)} frame  ~{gif_kb} KiB GIF")
    return built


def inject(data: dict) -> None:
    text = HTML.read_text(encoding="utf-8")
    marker_start = "<!-- MOVE_DATA_START -->"
    marker_end = "<!-- MOVE_DATA_END -->"
    if marker_start not in text or marker_end not in text:
        raise SystemExit("Marker MOVE_DATA_* tidak ditemukan di index.html")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    block = marker_start + "\n<script>window.ECTO_MOVES = " + payload + ";</script>\n" + marker_end
    text = re.sub(re.escape(marker_start) + r".*?" + re.escape(marker_end), lambda _: block, text, flags=re.S)
    HTML.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    result = build()
    inject(result)
    total = sum(len(v["anim"]) + len(v["still"]) for v in result.values()) * 3 // 4 // 1024
    print(f"Tersisipkan {len(result)} gerakan ke index.html (~{total} KiB data URI)")
