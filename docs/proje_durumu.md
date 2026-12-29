# Güvenli Rota: proje durumu ve devam notu

**Tarih:** 23.12.2026 · **main:** `39dab10` (PR #52 sonrası) · **CI:** main'de yeşil

Bu dosya projeye yeni bir bilgisayarda ya da yeni bir Claude Code oturumunda kaldığı yerden devam etmek için
yazıldı. Genel proje rehberi `CLAUDE.md`, görev sırası ve ekip promptları `docs/gorev_sirasi_ve_promptlar.md`.
Bu dosya ise güncel durumu, alınan kararları, açık kalan işleri ve hazır promptları içerir. Bir iş bittiğinde
ilgili satırı burada da güncelle.

---

## 1. Kısa özet

- Faz 0 (veri fizibilitesi) bitti: `reports/veri_fizibilite_raporu.md`.
- 1-7. işler main'de: sahne biçimi, sentetik sahne üreteci, gerçek veriden sahne (Antalya), görüş hattı,
  gözlemci görünürlüğü, görünürlük maliyetli A*, uçtan uca demo.
- 5. görüşme 24.11.2026'da yapıldı (dersin son zorunlu görüşmesi). Demo gösterildi. Danışman isteğe bağlı bir
  gözlemci kaldırma seçeneği önerdi: rota yol üstündeki bir gözlemciye ulaştığında o gözlemci kaldırılabilir ve
  o noktadan sonra onun görüşü hesaba katılmaz. Bu İş 12 oldu; ek özellik olarak ekleniyor, ana akıştan
  bağımsız ve gerekirse çıkarılabilir (bölüm 6). Notlar `CLAUDE.md`'de, "Toplantı 5 notları".
- Kalan işler:
  - **İş 8** (Özkan + Furkan): İş 11'den sonra `--building-density 0.02 0.1 --n-observers 4 --raycast` ile
    yeniden çalıştırıldı (08.12, bölüm 5). Furkan'ın kısmı H4 yorumu, raporda 8. bölüm.
  - İş 11 bitti: 11a senaryo ayarları ve entegrasyon testleri (İkbal, PR #35), 11b Antalya gözlemcileri
    (Feyiz, PR #31). Gözlemci kaldırma demosunun çıktıları yeni sentetik gözlemcilerle yeniden üretildi, 5.4 güncellendi
    (Feyiz, PR #41). Antalya görevleri artık commit edilmiş CSV'den okunuyor (Feyiz, PR #42).
  - İş 9 (PR #22), İş 10 ışın izleme (PR #24), İş 12b gözlemci kaldırma demosu (PR #32), İş 13 adlandırma
    (PR #21) ve P5b Antalya görev üreteci (PR #33) bitti.
  - **İş 14** final rapor ve sunum: raporun bütün bölümleri main'de. İki sürüm var:
    - Teslim edilecek sürüm: `docs/final_paper/` (Teams'teki ders şablonunun yapısı, Part A ve Part B; PR #51).
      `python scripts/build_paper.py --docx` ile `reports/final_paper.docx` üretilir. Öğrenci numaralı kapak yalnız
      yerelde: `docs/final_paper/00_cover.local.md` (git'te yok, asla commit edilmez).
      Teams'e yüklenecek dosya, aynı metnin ders şablonuna yerleştirilmiş hali: `CSE491_Final_Report_Template.docx`
      (Özkan'ın bilgisayarında, git'te yok). 29.12.2026'da ikisi eşitlendi: şablonda olmayan B.6 kaldırıldı, yapay zekâ
      kullanımı IV. bölümde bir cümleyle beyan ediliyor, danışmanın unvanı Doç. Dr. olarak düzeltildi.
    - Uzun sürüm: `docs/final_report/` (kaynak metin, 12 bölüm).
    - Sunum repo dışında, `guvenli-rota-sunum/` klasöründe: 15 slayt, hepsi dolu, konuşma notları Türkçe.
    - Kalan: Word dosyasını Teams'e yüklemek (son tarih 31.12.2026 23:59); demo yapılıp yapılmayacağına dair cevap.
  - Raporu birleştirme: `python scripts/build_report.py` (PR #43) bölümleri `reports/final_report.md`'de
    birleştirir, eksik bölümleri ve TBD satırlarını listeler; `--docx` pandoc ister.
- Testler: `pytest -q` sonucu yerelde 304 geçen (23.12) (trimesh, rtree ve güncel Antalya sahneleri kuruluyken); CI'da
  Antalya sahnesi isteyen 5 test atlanır. Antalya sahneleri `data/scenes/` altında yoksa ya da eskiyse ilgili testler atlanır ya da
  düşer: önce `python scripts/build_real_scene.py`.

## 2. İş tablosu (CLAUDE.md'deki işler)

| # | İş | Sorumlu | Durum |
|---|---|---|---|
| 1 | Görüş hattı modülü (`connectivity/line_of_sight.py`) | Furkan | Bitti, PR #11 |
| 2 | `Scene` sınıfı (`scene/core.py`) | Özkan | Bitti, PR #6 (taşma düzeltmesi PR #14) |
| 3 | Sentetik sahne üreteci (`scene/synthetic.py`) | İkbal | Bitti, PR #9 |
| 4 | Gözlemci görünürlüğü (`visibility/observer.py`) | Furkan | Bitti, PR #13 |
| 5 | Gerçek veriden sahne (`scene/converter.py`, `scripts/build_real_scene.py`) | Feyiz | Bitti, PR #12 |
| 6 | Görünürlük maliyetli A* (`routing/astar.py`, `routing/scene_route.py`) | İkbal | Bitti, PR #10 ve #16 |
| 7 | Uçtan uca demo (`scripts/demo_unseen_route.py`) | Özkan | Bitti, PR #15 |
| 8 | İlk deney (`scripts/exp_visibility.py`) | Özkan, Furkan | Bitti. İlk çalıştırma PR #19, ışın izlemeli zemin gerçeği PR #26, İş 11'den sonraki asıl çalıştırma (%2 ve %10 bina, 4 gözlemci, `--raycast`) bu PR'da. Sonuç bölüm 5'te ve README'de. Furkan'ın kısmı H4 yorumu (PR #26'daki yorumu) |
| 9 | CI, README, rapor taslağı, sunum planı | Özkan | Bitti. CI yeşil (PR #22; CI'da Antalya sahnesi isteyen 4 test atlanır); CI trimesh ve rtree'yi de kuruyor (PR #25). README Status ve katkı tablosu, rapor taslağı ve sunum planı PR #26'ya kadar güncel. Taslakta "planned" kalanlar İş 11 ve 12b |
| 10 | Işın izlemeyle zemin gerçeği (`visibility/ground_truth.py`) | Furkan | Bitti, PR #24. trimesh ile üçgen ağ; küçük 5 m sahnede ızgara hesabıyla %98,6 uyum; Embree olmadan 10 km rota yaklaşık 104 s. İş 8'e H4 referansı olarak bağlandı (PR #26) |
| 11 | Senaryo ayarları (gözlemciler arası en az mesafe, kuledeki gözlemci oranı), Antalya gözlemcilerinin rotaların yakınına taşınması ve entegrasyon testleri (`scene/synthetic.py`, `scripts/build_real_scene.py`, `tests/test_integration.py`) | İkbal, Feyiz | İş 11b bitti, PR #31: Antalya gözlemcileri en hızlı rotaları görecek şekilde taşındı (hücrelerin %19,7'si, en hızlı rotaların %45,5'i görünüyor; eskiden %3,9 ve %0,7), uyarı filtresi kaldırıldı. Bu bilinçli bir senaryo seçimi; raporda öyle yazılmalı. İş 11a bitti, PR #35 (İkbal): `min_spacing_m` (varsayılan None = min(1000 m, kenar/3)), `tower_fraction`, "fastest" adı, `tests/test_integration.py` (16 test). |
| 12 | Gözlemci kaldırma seçeneği, danışmanın önerisi (`routing/observer_removal.py`) | Furkan, Feyiz | Çekirdek bitti (İş 12a, PR #23). Demo (İş 12b, Feyiz) bitti, PR #32: `scripts/demo_observer_removal.py`, İş 11'den sonra yeniden üretildi: T3'te G2 kaldırılınca rota görünmeyen rotadan %0,5 uzun, görünürlük %4,3'ten %1,5'e iniyor; 10 görevin 7'sinde bir gözlemci kaldırılıyor (`reports/checks/demo_observer_removal_tasks.csv`). Ek özellik: ana akıştan bağımsız, gerekirse çıkarılır (bölüm 6). Rapordaki 5.4 PR #34'te, İş 11 sonrası yeniden üretim ve 5.4 güncellemesi PR #41'de. Prompt P15 |
| 13 | Adlandırma: w_vis = 0 rotası "shortest" değil "fastest" (demo, deney, README, rapor) | Özkan | Bitti: demo betiği, testi, demo çıktıları, README, sunum planı. `scene_route.py` docstring'i ve `test_scene_route.py` İkbal'in, onlara dokunulmadı |
| 14 | Final rapor bölümleri ve sunum (`docs/final_report/`, `docs/final_paper/`) | Herkes | Yazım bitti. 3.1, 5.3, 7.1-7.2 (İkbal, PR #46); 5.2 ve 8.6, 9.2, 3.2 (Furkan, PR #47-#49); 5.4 ve 9.1 düzeltmeleri (Feyiz, PR #50); 10, 11 ve ders şablonundaki rapor (Özkan, PR #51); Feyiz'in slayt metinleri (PR #52). Kalan: Teams'e yükleme ve olursa demo |
| P5b | Antalya için tohumlu görev üreteci (20 görev, yaya/araç, gündüz/gece) | Feyiz | Bitti, PR #33: `converter.generate_tasks` (seed 0). T1-T5 elle seçilmiş hâliyle kaldı, çünkü gözlemciler bunlara göre yerleştirildi; T6-T20 üreteçten. Her yaya/araç x gündüz/gece için 5 görev, araç uçları araç yolunda; 20 görevin hepsi iki sahnede de rota buluyor. Planlayıcı modu henüz kullanmıyor (araç görevleri yaya gibi planlanıyor). Antalya demosu yeniden çalıştırılırsa 20 görev arasından seçer. PR #42'den beri görevler `reports/checks/real_scene_antalya_tasks.csv`'den okunuyor, üreteç yalnız `--regenerate-tasks` ile çalışıyor |

## 3. Birleşen PR'lar

| PR | Yazar | İçerik |
|---|---|---|
| #1 | Ozkan177 | CLAUDE.md: Faz 0 bitti, WP1/WP2 planı |
| #2 | Bozkurt-FeyizAli | OSM bina katmanı (`scripts/build_buildings.py`, `check_buildings.py`) |
| #3 | muhammedceyhan | Eğim ızgarasında ağırlıklı A* prototipi |
| #4 | Ozkan177 | 5. görüşme planı: sahne biçimi belgesi, CI, görev sırası ve promptlar |
| #5 | Ozkan177 | Manifestte dosya başına tek satır, `log_download` güncelleme, piksel kontrol betiği |
| #6 | Ozkan177 | `Scene` sınıfı: yükle/kaydet/doğrula, `surface()`, `obstacle_mask()`, koordinat dönüşümleri |
| #7 | Ozkan177 | Değerlendirme metrikleri (`evaluation/metrics.py`) |
| #8 | Ozkan177 | Final rapor taslağı, sunum planı, README katkı tablosu |
| #9 | muhammedceyhan | Sentetik sahne üreteci (flat/hills, tohumlu, 5/10/30 m) |
| #10 | muhammedceyhan | A*'a `visibility_cost`, `w_vis`, `blocked` |
| #11 | Nightwolf37 | Görüş hattı modülü ve Antalya LOS demosu |
| #12 | Bozkurt-FeyizAli | Gerçek veri dönüştürücü ve iki Antalya sahnesi |
| #13 | Nightwolf37 | Gözlemci viewshed'i ve görünürlük maliyet katmanı |
| #14 | Ozkan177 | UTM ölçeğinde yanlış "extends outside" uyarısı düzeltmesi |
| #15 | Ozkan177 | Uçtan uca görünmeyen rota demosu |
| #16 | muhammedceyhan | Sahne üzerinde rota (`routing/scene_route.py`) |
| #17 | Ozkan177 | Proje durumu ve devam notu (`docs/proje_durumu.md`) |
| #18 | Ozkan177 | 5. görüşme sonrası plan: İş 10-14, gözlemci kaldırma seçeneği, "fastest" adı |
| #19 | Ozkan177 | İş 8 deneyi, ilk çalıştırma (`scripts/exp_visibility.py`) |
| #20 | Ozkan177 | Gözlemci kaldırma ek özellik olarak planlandı |
| #21 | Ozkan177 | İş 13: w_vis = 0 rotası "fastest" |
| #22 | Ozkan177 | İş 9: README, rapor taslağı ve sunum planı güncel |
| #23 | Nightwolf37 | İş 12a: gözlemci kaldırma çekirdeği (`routing/observer_removal.py`) |
| #24 | Nightwolf37 | İş 10: ışın izlemeyle zemin gerçeği (`visibility/ground_truth.py`) |
| #25 | Ozkan177 | CI'da trimesh ve rtree; PR #23 ve #24 sonrası durum |
| #26 | Ozkan177 | İş 8 deneyine ışın izlemeli H4 referansı (`--raycast`) |
| #27 | Ozkan177 | Final rapor: 2, 4 ve 5.1. bölümler |
| #28 | Ozkan177 | Final rapor: 11. bölüm, yapay zekâ kullanım beyanı |
| #29 | Ozkan177 | Final rapor: 12. bölüm, kaynakça |
| #30 | Bozkurt-FeyizAli | Final rapor: 6 (veri), 7 (tekrarlanabilirlik), 9 (veri sınırlılıkları) |
| #31 | Bozkurt-FeyizAli | İş 11b: Antalya gözlemcileri taşındı, uyarı filtresi kaldırıldı |
| #32 | Bozkurt-FeyizAli | İş 12b: gözlemci kaldırma demosu (`scripts/demo_observer_removal.py`) |
| #33 | Bozkurt-FeyizAli | P5b: Antalya için tohumlu görev üreteci, 20 görev |
| #34 | Bozkurt-FeyizAli | Final rapor: 5.4 gözlemci kaldırma |
| #35 | muhammedceyhan | İş 11a: `min_spacing_m`, `tower_fraction`, entegrasyon testleri, "fastest" adı |
| #36 | Ozkan177 | PR #25-#35 sonrası durum |
| #37 | Ozkan177 | İş 11 sonrası demo ve İş 8 deneyi yeniden çalıştırıldı; demo yalnız yaya görevleri |
| #38 | Ozkan177 | Final rapor: 8. bölüm; 11.2 GitHub kaydına göre düzeltildi |
| #39 | Ozkan177 | Final rapor: 1. bölüm, özet |
| #40 | Ozkan177 | Rapor 1 ve 8 sonrası sunum planı ve durum |
| #41 | Bozkurt-FeyizAli | Gözlemci kaldırma demosu İş 11 sonrası yeniden üretildi, 5.4 güncellendi (Özkan onayladı) |
| #42 | Bozkurt-FeyizAli | Antalya görevleri commit edilmiş CSV'den okunuyor, `--regenerate-tasks` (Özkan onayladı) |
| #43 | Ozkan177 | Final rapor: 5.0 mimari, 10 Senior Design II taslağı, `scripts/build_report.py`, promptlar P17-P21 |
| #44 | Ozkan177 | PR #41-#43 sonrası durum |
| #45 | Ozkan177 | Raporu docx'e çevirirken şekil yolu düzeltmesi |
| #46 | muhammedceyhan | Final rapor: 3.1, 5.3, 7.1-7.2 (Furkan onayladı) |
| #47 | Nightwolf37 | Final rapor: 5.2 ve 8.6 H4 analizi, `scripts/check_h4_understatement.py` (İkbal onayladı) |
| #48 | Nightwolf37 | Final rapor: 9.2; `09_data_limitations.md` -> `09_1_data.md` |
| #49 | Nightwolf37 | Final rapor: 3.2 |
| #50 | Bozkurt-FeyizAli | Final rapor: 5.4 ve 9.1 düzeltmeleri (Furkan onayladı) |
| #51 | Ozkan177 | Ders şablonundaki rapor (Part A, Part B), `scripts/build_paper.py`, 10 ve 11 (Furkan onayladı) |
| #52 | Bozkurt-FeyizAli | Kısım 3 ve 9 için slayt metinleri ve konuşma notları (`docs/presentation_feyiz.md`) |

#30-#34 inceleme olmadan, yazarı tarafından birleştirildi (08.12.2026).

GitHub kullanıcı adları: Özkan = Ozkan177, İkbal = muhammedceyhan, Feyiz = Bozkurt-FeyizAli, Furkan = Nightwolf37.

## 4. main'deki kod: kısa API rehberi

```python
from guvenli_rota.scene import Scene, SceneError                 # scene/core.py
scene = Scene.load("data/scenes/antalya_dem_buildings")           # doğrular; hata dosya ve alan adını söyler
scene.surface(); scene.obstacle_mask(); scene.world_to_cell(x, y); scene.cell_to_world(r, c)

from guvenli_rota.scene.synthetic import make_scene               # scene/synthetic.py
s = make_scene("hills", seed=0, resolution_m=10, building_density=0.10, n_observers=3, n_tasks=10)
# gözlemci, engel ve görevler 5 m tabanda üretilir: aynı seed'de 5/10/30 m sahneleri aynı noktaları paylaşır

from guvenli_rota.routing.scene_route import scene_visibility, plan_task   # routing/scene_route.py
vis = scene_visibility(scene, "day")                              # yavaş kısım; sahne başına bir kez
res = plan_task(scene, task, w_vis=0.0, visibility=vis)           # AStarResult: path, cost, visibility_cost, visible_cells

from guvenli_rota.evaluation.metrics import (path_to_xy, resample_route, route_length_m, visible_fraction,
                                             visible_length_m, length_increase, paired_summary, agreement)
```

- `routing/astar.py`: `astar(slope, start, goal, cell_size, visibility_cost=None, w_vis=0, blocked=None)`.
  Başlangıç ya da hedef bloklu veya geçilmez bir hücredeyse `ValueError` verir.
- `visibility/observer.py`: `observer_viewshed(...)` ve `visibility_cost(...)`. Hücre başına, o hücreyi gören
  gözlemci sayısını (ağırlıklıysa ağırlıklı toplamını) verir.
- `evaluation/metrics.py`: rotalar dünya koordinatında tutulur. 30 m'de planlanan bir rota, aynı origin'li 5 m
  sahnenin görünürlüğüyle ölçülebilir (`visible_fraction` docstring'indeki örneğe bak).
  `paired_summary` bütün farklar sıfır olduğunda p = 1 ve etki = 0 döndürür, hata vermez.
- Betikler:

  | Betik | Ne yapar | Süre |
  |---|---|---|
  | `scripts/build_real_scene.py` | Antalya'nın iki sahnesini üretir | ~8 dk |
  | `scripts/demo_unseen_route.py` | Demo | ~1,5 dk |
  | `scripts/make_synthetic_scenes.py` | Sentetik sahneleri `data/scenes/` altına yazar | |
  | `scripts/check_data_pixels.py` | DEM ve WorldCover piksel parmak izi | |
  | `scripts/exp_visibility.py` | İş 8 deneyi: 5 seed x 3 çözünürlük x 10 görev x 2 rota; `--raycast` ile zemin gerçeği | ~2,5 dk (masaüstü, Embree ile) |

**Ölçülen süreler** (laptop, hills sahnesi, 3 km x 3 km, varsayılan parametreler):

| Çözünürlük | Izgara | Görünürlük (sahne başına) | A* (rota başına) |
|---|---|---|---|
| 5 m | 600 x 600 | ~15 s | ~1,3 s |
| 10 m | 300 x 300 | ~2 s | ~0,35 s |
| 30 m | 100 x 100 | ~0,1 s | çok kısa |

Seed 0-4 ve üç çözünürlükte, varsayılan parametrelerle 150 görevin hiçbirinde A* başarısız olmadı.

## 5. Mevcut sonuçlar

- **Faz 0 ve H1 ön denemesi:** `reports/veri_fizibilite_raporu.md`. Antalya'da site yoğunluğu ile Ookla hızı
  arasındaki ilişki zayıf ama pozitif. Sayılar raporda ve `reports/checks/h1.csv` içinde.
- **Demo** (`reports/checks/demo_unseen.csv`, şekiller `reports/figures/demo_unseen_*.png`; İş 11'den sonra,
  08.12; yalnız yaya görevleri, çünkü planlayıcı araç modunu kullanmıyor ve Antalya araç görevleri yerel yol
  rasterine bağlı):

  | Sahne | Görev | Rota | Uzunluk (m) | Uzama | Görünür |
  |---|---|---|---|---|---|
  | synthetic_hills_s2_10m | T8 | en hızlı (fastest) | 2760 | %0 | %60,1 |
  | synthetic_hills_s2_10m | T8 | görünmeyen (w_vis = 5) | 2877 | %4,2 | %10,6 |
  | antalya_dem_buildings | T6 | en hızlı (fastest) | 8612 | %0 | %60,3 |
  | antalya_dem_buildings | T6 | görünmeyen (w_vis = 5) | 11362 | %31,9 | %0,0 |

  Antalya gözlemcileri elle seçilen görevlerin en hızlı rotalarını izleyecek şekilde konduğu için (İş 11b)
  oradaki yüksek görünürlük kısmen senaryo seçimi. T6 üreteçten gelen bir görev. 5. görüşmede gösterilen eski
  demo: sentetikte %83'e karşı %9,8 (%17,6 uzun); Antalya'da %3,1, çünkü eski gözlemciler şehri görmüyordu.
- **İş 8** (`reports/checks/exp_visibility.csv` ve `exp_visibility_summary.csv`, README'de Experiments):
  hills, seed 0-4, 5/10/30 m, %2 ve %10 bina, 4 gözlemci (en az 1000 m arayla), 10 görev, w_vis = 5,
  `--raycast` (5 m ağ, 1 m örnekleme). 600 rotanın hiçbiri atlanmadı. Süre 333 s. Görünürlük değerleri 5 m
  referans ızgarasından.
  - H5, %2 bina: en hızlı rota medyan %20 görünür (en çok %50); görünmeyen rota 5 m'de %1,5, medyan %4,7 uzun.
    Görünmeyen rota 50 görevin 49'unda (5 m), 47'sinde (10 m), 46'sında (30 m) daha az görünür; Wilcoxon
    p 4e-13'ün altında.
  - H5, %10 bina: rotalar az görünüyor (en hızlı rota medyan %1,3; 13-14 görevde iki rota da tamamen
    görünmez). Etki tutarlı ama zayıf: 36/28/24 görevde daha az, 30 m'de 10 görevde daha çok görünür;
    p 3e-11, 1e-05, 0,013.
  - H4, zemin gerçeğine göre ortalama mutlak hata: %2 binada 1,41 / 2,59 / 7,07, %10 binada 0,45 / 1,12 /
    5,04 yüzde puan (5/10/30 m); Spearman rho 0,97 → 0,84 ve 0,88 → 0,61. 30 m ızgara görünürlüğü abartıyor
    (ortalama hata +2,45 ve +3,84 puan), 5 ve 10 m biraz eksik gösteriyor. H4'ü destekliyor.
  - İlk çalıştırma (%10 bina, 3 gözlemci, PR #19 ve #26) bu sonuçlarla değiştirildi.

## 6. Kararlar ve bilinen sorunlar

**Veri:**
- `data/data_manifest.csv`'de her dosya için tek satır var (PR #5) ve bunlar 28.10.2026 indirmeleri.
  Feyiz'in 06.11.2026'da yeniden indirdiği DEM ve WorldCover dosyaları farklı dosya hash'i veriyor.
  Pikseller aynı mı diye `scripts/check_data_pixels.py` yazıldı (referans: `reports/checks/data_pixels.csv`).
  Feyiz'in karşılaştırması (08.12): DEM ve WorldCover pikselleri iki kontrolde de referansla aynı; farklı olan
  yalnız dosya kodlaması.
- `data/processed/antalya_periurban/roads.tif` bilgisayarlar arasında farklı olabilir: Özkan'ın 28.10 rasteriyle
  `build_real_scene.py` yaya görevlerini (T1-T10) aynı, araç görevlerini (T11-T20) farklı üretiyor (08.12).
  Özkan'daki raster (28.10): 46.615 araç yolu hücresi (kod 1-5); Feyiz'deki (06.11): 46.688. Girdi
  `osm_roads.osm` iki makinede aynı (SHA256 `e320fd7e…`), bugünkü sürümler de aynı (osmnx 2.2.0, rasterio
  1.5.2, shapely 2.2.0); fark büyük olasılıkla 28.10'daki kütüphane sürümlerinden. Asıl sorun üretecin bu farka
  duyarlı olması. Karar (08.12): `build_real_scene.py` görevleri commit edilmiş
  `reports/checks/real_scene_antalya_tasks.csv`'den okuyor, üreteç yalnız dosya yokken ya da `--regenerate-tasks`
  ile çalışıyor (Feyiz, PR #42). Sahneler bununla bayt bayt aynı çıktı. Demo şimdilik yalnız
  yaya görevlerini kullanıyor (PR #37); bu birleşince araç görevleri de makineden bağımsız.
- OpenCelliD `286.csv.gz` bir anlık görüntü: yeniden indirilirse farklı bir dosya gelir ve günlük indirme limiti
  2. **Asla yeniden indirme, kopyala.**

**Sahne ve görünürlük:**
- Sahne biçimi v0.1 (`docs/scene_format.md`). Değişiklik için önce o belgeyi ve `format_version`'ı güncelleyen ayrı
  bir PR gerekiyor.
- Engel taşma kontrolü sahne dışında kalan alana bakıyor (PR #14): tamamen dışarıdaki engel hata, %0,0001'den
  fazla taşan engel uyarı veriyor. `scripts/build_real_scene.py`'nin 34-35. satırlarındaki uyarı filtresine artık
  gerek yok. Dosya Feyiz'in, o yüzden dokunulmadı.
- Sentetik sahneler commit edilmez, tohumdan yeniden üretilir.
- `make_observers`'ta `min_spacing_m` varsayılanı `None` olacak: min(1000 m, sahne kenarı / 3). Elle verilen değer
  aynen kullanılır, 0 kuralı kapatır, sığmazsa hangi gözlemcide takıldığını söyleyen `ValueError`. Böylece küçük
  test sahnelerindeki testler (başkalarının test dosyaları dahil) değişmeden geçer; 3 km'lik sahnelerde aralık
  1000 m. Gözlemciler yer değiştirdiği için demo ve İş 8 deneyi İş 11a'dan sonra yeniden çalıştırılacak; bu
  çıktıları İkbal değil Özkan günceller. (Karar 08.12.2026, İkbal'in önerisi.)
- `antalya_dem` sahnesinde arazi bir DSM, yani `terrain_is_surface = true`. Eğimde bina kenarları da var;
  `scene_route` docstring'inde bu bir sınırlılık olarak yazılı.

**Rota ve metrikler:**
- "En hızlı rota" (fastest) `w_vis = 0`, yani eğim ağırlıklı en düşük maliyetli rota; en az metre değil. Bu yüzden görünmeyen
  rota birkaç metre daha kısa çıkabilir (Antalya T2).
- `evaluation/metrics.py` içinde 30 m hücre sınırından geçen bölgeler için test bilerek yok: iki çözünürlük
  arasındaki fark fonksiyonun hatası değil, H4'ün ölçmek istediği ızgara hatası.
- Demo betiği `scene_route.py`'den önce yazıldı. Görünürlük ve rotayı kendi yardımcılarıyla aynı formülle
  hesaplıyor ve her görevi gündüz görünürlüğüyle değerlendiriyor (Antalya T5 aslında `night`). `plan_task` ise
  görevin kendi zamanını kullanıyor. İsteğe bağlı sadeleştirme: demo `scene_route`'u kullansın.
- Gözlemci kaldırma seçeneğinde (İş 12) kaldırma, rota gözlemcinin hücresine ya da komşu hücresine ulaştığında
  olur. Gözlemciye yaklaşırken o gözlemcinin görüşü hâlâ sayılır.
- İş 12 bir ek özellik: varsayılan kapalı, yalnız kendi dosyalarında (`routing/observer_removal.py`, `tests/test_observer_removal.py`, `scripts/demo_observer_removal.py` ve çıktıları, rapordaki 5.4). Ana akıştaki modüller (sahne, görünürlük, A*, `scene_route`, demo, İş 8 deneyi) onu import etmez ve onun için değiştirilmez; `routing/__init__.py` de onu dışa açmaz. Gerekirse bu dosyalar silinip rapordaki 5.4 çıkarılarak geri alınır, başka hiçbir test ya da betik bozulmaz. Önceliği İş 8, 11 ve 13'ün arkasında; final teslimine yetişmezse raporda "ek özellik, sıradaki iş" olarak geçer. (Karar 03.12.2026.)

**Açık işler (29.12.2026):**
- **Özkan:** `CSE491_Final_Report_Template.docx`'in kapağına teslim tarihini yazıp Teams'teki "Final Report" ödevine
  yüklemek. Teams'te beş görüşme formunun yüklü olduğunu kontrol etmek.
- **Demo:** final demosu olup olmayacağı soruldu, cevap bekleniyor. Olursa: sunum dosyasını ekibe göndermek, süre
  tutarak prova, demoyu sunum yapılacak bilgisayarda denemek, savunma hazırlığı (P20-H: herkes commit ettiği her
  satırı açıklayabilmeli).
- **Karar bekleyen:** kod için LICENSE dosyası (veri lisansları ayrı) ve `v0.1-cse491` etiketi.
- Promptlar P17-P21 tamamlanan işlere ait; P20-H (savunma) hâlâ geçerli.

## 7. Hazır promptlar

### 7.1 Yeni bilgisayar kurulumu (masaüstünde ilk iş)

Proje klasörünü VS Code'da aç ve Claude Code'a bunu yapıştır:

```text
Güvenli Rota projesine bu bilgisayarda devam ediyorum. GitHub: https://github.com/Ozkan177/guvenli-rota.git
data/, .env ve docs/*.docx git'te yok; bunları silme, değiştirme, commit etme. .env dosyasının içeriğini okuma ve ekrana yazma. Hiçbir veriyi indirme.

1. Klasörün durumuna bak:
   a) .git varsa: git status ve git log --branches --not --remotes ile commitlenmemiş değişiklik ya da GitHub'a gönderilmemiş commit var mı göster. Varsa dur ve bana sor. Yoksa git fetch origin, git checkout main, git pull.
   b) .git yok ama proje dosyaları varsa (eski kopya): önce data/, .env ve docs/*.docx dosyalarını bir üst dizinde guvenli-rota-yedek/ klasörüne kopyala. Sonra git init, git remote add origin <yukarıdaki adres>, git fetch origin, git checkout -f -B main origin/main. data/data_manifest.csv git'te izleniyor, repodaki hali geçerli; diğer data/ dosyalarına dokunulmaz. git status ile git'te olmayan dosyaları listele, hiçbirini silme.
   c) Klasör boşsa: git clone <yukarıdaki adres> .
2. CLAUDE.md ve docs/proje_durumu.md dosyalarını baştan sona oku.
3. git config user.name "Ozkan177". user.email olarak git log'da Ozkan177'nin kendi commitlerinde (noreply olmayan) kullanılan e-postayı kullan.
4. .venv adında sanal ortam kur, pip install -r requirements.txt ve pip install -e . çalıştır.
5. Veri kontrolü:
   - data/raw ve data/processed var mı bak. Yoksa dur ve bana söyle; laptoptan kopyalayacağım.
   - Varsa data/data_manifest.csv'deki her dosyanın SHA256'sını hesapla; eksik ya da farklı olanları tablo halinde göster. data/raw/opencellid/286.csv.gz için ayrıca söyle.
   - python scripts/check_data_pixels.py çalıştır. Ardından git diff --stat reports/checks/data_pixels.csv boş olmalı. Değilse farkı göster, dosyayı git checkout ile geri al.
   - data/scenes/antalya_dem_buildings yoksa bana sor. Onay verirsem PYTHONPATH=src python scripts/build_real_scene.py çalıştır (~8 dk). Bu betik reports/ altındaki izlenen dosyaları yeniden yazabilir; değişen dosyaları göster ve git checkout ile geri al.
6. .env dosyasının sadece var olup olmadığını kontrol et.
7. pytest -q çalıştır. Sonucu docs/proje_durumu.md'deki test sayısıyla karşılaştır.
8. gh auth status çalıştır. .claude/settings.json'da attribution ayarının commit ve PR için boş olduğunu kontrol et.
9. Kısa özet ver: ne hazır, ne eksik, git branch -a çıktısı ve main'in son commiti. docs/proje_durumu.md'deki sıradaki işe (İş 8) başlamaya hazır mıyız, söyle. Başka bir işe başlama, onayımı bekle.
```

### 7.2 İş 8: ilk deney (güncel API'ye göre; `docs/gorev_sirasi_ve_promptlar.md`'deki P8'in yerine)

İş 8 Furkan'la ortak. Ders kuralı gereği herkes kendi işini kendi hesabıyla commitliyor. Başlamadan önce kimin neyi
yazacağını Furkan'la konuş. Bu prompt betiği ve testleri Özkan'ın yazacağını varsayıyor.

```text
CLAUDE.md ve docs/proje_durumu.md'yi oku. main'i çek, feature/exp-visibility dalını aç.

scripts/exp_visibility.py:
- Sahneler: make_scene("hills", seed, res) ile, seed 0-4 ve res 5/10/30 m. building_density, n_observers, n_tasks ve w_vis argparse ile verilsin. Varsayılanlar: make_scene'in kendi varsayılanları ve demoyla aynı olsun diye w_vis = 5. Gözlemci ve görev noktaları 5 m tabanda üretildiği için üç çözünürlükte aynı olmalı; bunu bir kontrolle doğrula.
- Her sahne için görünürlüğü bir kez hesapla: routing.scene_route.scene_visibility(scene, "day"). Rotalar: plan_task(scene, task, w_vis=0, visibility=vis) ve plan_task(scene, task, w_vis=W, visibility=vis).
- Başkasının modülünü (scene_route, astar, observer, synthetic, converter) değiştirme. Bir şey eksikse dur ve bana söyle.
- Ölçüm (evaluation/metrics.py):
    xy = path_to_xy(scene, res.path); pts = resample_route(xy, 1.0)
    tahmin   = visible_fraction(pts, scene, vis > 0)        # rotanın kendi çözünürlüğü (planlayıcının gördüğü)
    referans = visible_fraction(pts, scene_5m, vis_5m > 0)  # aynı seed'in 5 m sahnesi
  5 m'de tahmin ve referans aynı çıkmalı.
- A* rota bulamazsa ya da başlangıç/hedef bloklu olduğu için ValueError verirse o satırı status=skipped ve nedeniyle yaz, deneyi durdurma.
- reports/checks/exp_visibility.csv: her satır bir (seed, resolution_m, task, route) olsun. Sütunlar: status, length_m, length_increase_pct, visible_est_pct, visible_ref_pct, error_pp (tahmin - referans, yüzde puan), astar_s, visibility_s.
- reports/checks/exp_visibility_summary.csv: çözünürlük başına
  - H5: en hızlı ve görünmeyen rotanın referans görünürlüğü için paired_summary(fastest, unseen): medyanlar, çeyrekler, Wilcoxon p ve rank-biserial.
  - H4: agreement(tahmin, referans): Spearman rho, p ve ortalama mutlak fark. Ayrıca error_pp'nin medyanı ve çeyrekleri. 5 m satırında H4 tanım gereği mükemmel çıkar, bunu not et. Referansın zemin gerçeği değil 5 m ızgara olduğunu da yaz (zemin gerçeği İş 10'da).
  Sonuç zayıf çıksa da olduğu gibi yaz.
- w_vis = 0 rotasını tablo, şekil ve sütun adlarında 'fastest' diye adlandır; 'shortest' kullanma.
- Toplam süreyi ölç ve yazdır (laptopta tahmin ~5 dk: 5 m'de görünürlük ~15 s/sahne, A* ~1,3 s/rota). 10 dakikayı geçerse görev sayısı --n-tasks ile küçültülebilsin.
- pandas ve matplotlib'i fonksiyonların içinde import et; CI'da kurulu değiller.

Testler (tests/test_exp_visibility.py):
- size_m=600 küçük sahneler kullan.
- 5 m'de tahmin ve referans aynı.
- Satır sayısı = seed x çözünürlük x görev x 2.
- skipped satırı doğru yazılıyor.
- Özet fonksiyonu, elle hesaplanabilen küçük bir tabloda doğru medyanı ve p değerini veriyor.

README'ye "Experiments" bölümü ekle: komut, çıktılar ve özet tablosu. Sayılar CSV'den gelsin, uydurma yok. docs/proje_durumu.md'de İş 8'in satırını güncelle.
Küçük commitler at, pytest -q geçsin. Push etmeden önce bana sor. PR açıklamasında Co-Authored-By ya da Claude satırı olmasın.
```

### 7.3 İş 9'un kalanı: README ve belgeler (03.12.2026'da yapıldı; yeni işler birleşince aynı adımlar tekrarlanabilir)

```text
CLAUDE.md ve docs/proje_durumu.md'yi oku. main'i çek, feature/docs-meeting5 dalını aç.
1. README'nin Status bölümünü main'deki gerçek duruma göre güncelle. İş 1-8'in durumu ve PR numaraları docs/proje_durumu.md'de.
2. README'deki "Team and contributions" tablosunu PR #9 ve sonrasıyla güncelle. Yazarları gh pr list ile kontrol et.
3. docs/final_report_outline.md ve docs/presentation_plan.md'de artık main'de olan dosyaların "(planned, Task N)" ve "(in review)" işaretlerini kaldır. Demo ve deney çıktılarını kaynak olarak ekle; sonuç olmayan yerde TBD kalsın.
4. gh run list ile main'deki son CI çalışmalarını kontrol et. pytest -rs ile CI'da hangi testlerin atlandığını ve nedenini yaz.
Sayı uydurma. Küçük commitler at. Push etmeden önce bana sor. PR açıklamasında Claude satırı olmasın.
```

## 8. Yeni bilgisayarda gerekenler (git'te olmayanlar)

| Ne | Boyut (laptopta) | Nasıl taşınır | Kopyalanamazsa |
|---|---|---|---|
| `data/raw/` | ~750 MB | USB, harici disk ya da bulut sürücü | Çoğu indirme betikleriyle yeniden alınır. **Ama `opencellid/286.csv.gz` mutlaka kopyalanmalı.** |
| `data/processed/` | ~2,4 MB | aynı | `scripts/build_grid.py`, `scripts/build_buildings.py` |
| `data/scenes/` | ~44 MB | aynı | `scripts/build_real_scene.py` (~8 dk) |
| `.env` | 1 satır | elden, güvenli yoldan; GitHub ya da sohbet üzerinden değil | OpenCelliD hesabından token yeniden alınır |
| `docs/*.docx` | 2 dosya | aynı | Rapordaki Introduction ve Requirements bölümleri bunlara dayanıyor |

En kolayı: laptoptaki `data/` klasörünün tamamını (yaklaşık 800 MB), `.env` dosyasını ve `docs/*.docx`
dosyalarını birlikte kopyalamak. `.venv/` kopyalanmaz, yeni bilgisayarda kurulur. Kopyaladıktan sonra 7.1'deki
promptun 5. adımı her şeyi manifestle doğrular.

Masaüstü, Faz 0'ın yapıldığı eski bilgisayarsa `data/raw` ve `data/processed` büyük olasılıkla zaten orada ve
aynıdır, çünkü laptoptaki veri oradan geldi. Yine de doğrula. Eksik olan muhtemelen sadece `data/scenes/`.

## 9. Çalışma kuralları (özet; ayrıntı CLAUDE.md'de)

- **Git akışı:**
  - Her iş kendi `feature/<konu>` dalında yapılır ve main'e PR ile birleşir. main'e doğrudan commit yok.
  - Push etmeden önce kullanıcıya sor.
  - Herkes kendi modülüne dokunur; dosya sahipleri `docs/gorev_sirasi_ve_promptlar.md`'nin başında.
- **Commit ve PR metinleri:**
  - Commit mesajları kısa ve İngilizce.
  - Co-Authored-By, "Generated with Claude Code" gibi satırlar yok. `.claude/settings.json` bunları kapatıyor.
- **Dil:** Kod ve yorumlar İngilizce. Rapor ve ekip belgeleri Türkçe; README İngilizce.
- **Sayılar:** Uydurma. Sonuç yoksa TBD yaz, zayıf sonucu zayıf olarak yaz.
- **CI:**
  - Kurulu paketler: numpy, scipy, networkx, pyyaml, pyproj, rasterio, shapely, trimesh, rtree, pytest.
  - pandas ve matplotlib kurulu değil. Testlerin import ettiği betiklerde bunları fonksiyon içinde import et.
  - Veri isteyen testler veri yoksa atlanır (Antalya testleri gibi).
- **Veri:**
  - `data/` ve `.env` asla commit edilmez.
  - Manifeste `common.log_download` ile yazılır; dosya başına tek satır ve LF satır sonu.
- **Windows'ta:** Git `core.autocrlf=true`, yani "LF will be replaced by CRLF" uyarıları normal. Python yolu `.venv/Scripts/python`.

## 10. Takvim

| Tarih | Ne |
|---|---|
| 1 Aralık | 5. görüşmenin imzalı formu Teams'e |
| 2-6 Aralık | İş 8 deney, İş 11 senaryo ayarları ve entegrasyon testleri, İş 13 adlandırma |
| 9 Aralık | İş 12 gözlemci kaldırma seçeneği (ek özellik; yetişmezse raporda sıradaki iş) |
| 12-18 Aralık | Final rapor bölümleri (İş 14, P12-H) |
| 14-20 Aralık | Rapor, repo ve README'nin son hali, `v0.1-cse491` etiketi (P13-Ö) |
| Final dönemi | Sunum ve demo (P14-H); akış `docs/presentation_plan.md`'de |
