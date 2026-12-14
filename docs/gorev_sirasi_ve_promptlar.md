GÜVENLİ ROTA: GÖREV SIRASI VE CLAUDE CODE PROMPTLARI
(5. görüşme ve dönem sonu teslimleri için, 19.11.2026)

NOT (30.11.2026): 5. görüşme 24.11.2026'da yapıldı. Aşama 0-4'ün çoğu bitti; güncel durum docs/proje_durumu.md'de. Yeni işler P15 ve P16.
NOT (14.12.2026): Final teslimi için yeni promptlar dosyanın sonunda: P17-İ, P18-F, P19-Fe, P20-H, P21-H.

======================================================================
A. GÖREV SIRASI
======================================================================

Ortak kurallar (çakışma olmasın diye):
- Herkes kendi dalında, kendi dosyalarında çalışır. Aynı dosyaya iki kişi dokunmaz:
  routing/astar.py: İkbal | visibility/: Furkan | scene/synthetic.py: İkbal
  scene/converter.py: Feyiz | scene/__init__.py, scene/core.py, .github/: Özkan
- requirements.txt'e yeni paket eklerken sadece kendi satırını ekle, PR açıklamasında yaz.
- Her PR'ı bir kişi daha gözden geçirir, main'e Özkan birleştirir. Birleştirdikten sonra herkes git pull yapar.
- Bir görev başkasının işini bekliyorsa beklerken o işin sahte (elle yazılmış küçük) girdisiyle test yaz, birleşince gerçeğine bağla.

AŞAMA 0 (20-22 Kasım) - hazırlık
  Özkan  : feature/meeting5-plan PR'ını main'e birleştir (CLAUDE.md, scene_format.md, CI). Laptop kurulumu (P0-Ö).
  Herkes : main'i çek, ortamı kur, testleri çalıştır (P0-H).
  Furkan : İş 1, görüş hattı dalını yeniden çalıştır ve PR aç (P1-F).

AŞAMA 1 (22-25 Kasım) - temel
  Özkan  : İş 2, Scene sınıfı (P2-Ö). Diğer işlerin çoğu buna bağlı, önce bu bitmeli.
  İkbal  : İş 3'ün ilk yarısı, arazi ve bina üretimi (Scene'den bağımsız kısım) (P3-İ).
  Feyiz  : İş 5'in ilk yarısı, OSM bina yüksekliklerinin çıkarılması (P5-Fe).
  Furkan : İş 1 birleşince İş 4'e başla (P4-F).

AŞAMA 2 (25-29 Kasım) - parçalar
  İkbal  : İş 3'ü bitir, çıktıyı Scene ile kaydet (P3-İ devamı).
  Feyiz  : İş 5'i bitir, Antalya'nın iki sahnesi (P5-Fe devamı).
  Furkan : İş 4, gözlemci görünürlüğü ve görünürlük maliyeti (P4-F).
  Özkan  : PR'ları gözden geçir, birleştir. Final rapor taslak başlıkları (P9-Ö, ilk kısım).
  -> 29 Kasım: 11. hafta kontrol noktası. Çekirdek bileşenleri danışmana göster (sahne + görünürlük + A*).

AŞAMA 3 (29 Kasım-2 Aralık) - rota
  İkbal  : İş 6, görünürlük maliyetiyle A* (P6-İ).
  Furkan : İş 10 başlangıcı, ışın izlemeyle zemin gerçeği (P10-F). Yetişmezse 5. görüşmede "sıradaki iş" olarak sunulur.
  Feyiz  : Gerçek sahnede yaya/araç ve gündüz/gece görev setinin hazırlanması (P5b-Fe).

AŞAMA 4 (2-6 Aralık) - entegrasyon
  Özkan  : İş 7 uçtan uca demo (P7-Ö), İş 9 CI/README/rapor planı (P9-Ö).
  Özkan + Furkan : İş 8 ilk deney (P8).
  İkbal + Feyiz  : Entegrasyon testleri ve hata düzeltme (P11-İFe).

5. GÖRÜŞME (7-11 Aralık arası bir gün, 12-13. hafta)
  Götürülecekler: demo şekilleri, exp_visibility.csv özeti, CI'ın yeşil olduğu ekran, final rapor ve sunum planı.
  İmzalı formu 1 hafta içinde Teams'e yükle. 13. haftanın sonunda 5 form Teams'te olmalı.

AŞAMA 5 (12-20 Aralık) - 13-14. hafta, test ve belgeler
  Herkes : Kendi bölümünün final rapor taslağı ve README'deki "kim ne yaptı" satırı (P12-H).
  Özkan  : Raporu birleştir, README'yi son haline getir, sürüm etiketi (P13-Ö).

AŞAMA 6 (15. hafta / final dönemi)
  Herkes : Sunum ve demo provası, Senior Design II planı (P14-H).

======================================================================
B. PROMPTLAR
======================================================================
Her promptu ilgili kişi kendi bilgisayarında, repo klasöründe açtığı Claude Code'a yapıştırır.
Hepsi CLAUDE.md'yi okuyarak başlar; proje bağlamı orada.

----------------------------------------------------------------------
P0-Ö  ÖZKAN: LAPTOP KURULUMU (Aşama 0)
----------------------------------------------------------------------
(VS Code'da zip'ten açılan proje klasörünü aç, Claude Code'a bunu ver. Hepsini Claude Code yapar.)

Bu klasör, projenin eski bilgisayardan zip ile getirilmiş bir kopyası. İçindeki data/ klasörü, .env dosyası ve docs/ altındaki .docx dosyaları git'te yok. Bunları silme, değiştirme, commit etme. .env dosyasının içeriğini okuma ve ekrana yazma. Bu klasörü GitHub'daki https://github.com/Ozkan177/guvenli-rota.git reposuna bağlayıp güncel hale getirmek istiyorum:

1. Önce data/, .env ve docs/*.docx dosyalarını bu klasörün bir üst dizininde guvenli-rota-yedek/ klasörüne kopyala.
2. Klasörde .git var mı bak.
   a) Varsa: git status ve git log --all ile GitHub'a gönderilmemiş commit ya da değişiklik var mı göster. Varsa dur ve bana sor. Yoksa git fetch origin, git checkout main, git pull.
   b) Yoksa: git init, git remote add origin https://github.com/Ozkan177/guvenli-rota.git, git fetch origin, git checkout -f -B main origin/main. Bu komut sadece git'teki dosyaları repodaki haliyle yazar; data/, .env ve .docx dosyalarına dokunmaz. Sonra git status ile git'te olmayan dosyaları listele, hiçbirini silme.
3. data/, .env ve .docx dosyaları hâlâ yerinde mi kontrol et. Değilse yedekten geri koy.
4. git config user.name "Ozkan177". user.email olarak git log'da Ozkan177'nin commitlerinde kullanılan e-postayı kullan.
5. .venv adında sanal ortam kur, etkinleştir, pip install -r requirements.txt ve pip install -e . çalıştır.
6. data/data_manifest.csv'deki SHA256 değerlerini data/ altındaki dosyalarla karşılaştır. Eksik ya da farklı dosyaları tablo halinde göster. Hiçbir şeyi indirme. Özellikle data/raw/opencellid/286.csv.gz'nin SHA256'sı manifesttekiyle aynı mı, ayrıca söyle.
7. pytest -q çalıştır.
8. .claude/settings.json'da attribution ayarının commit ve PR için boş olduğunu kontrol et.
9. Sonunda bana kısa bir özet ver: ne hazır, ne eksik, git branch -a çıktısı ve hangi dalların main'e birleşmediği.

----------------------------------------------------------------------
P0-H  HERKES: ORTAMI GÜNCELLE (Aşama 0)
----------------------------------------------------------------------
main'e geç ve git pull yap. CLAUDE.md'yi baştan oku, özellikle "Şu anki aşama" bölümündeki iş tablosunu ve docs/scene_format.md'yi. pip install -e . ve pytest -q çalıştır. Bana şunları söyle: tablodaki benim işlerim neler, hangi işi kimden bekliyorum, ilk hangi dalı açmalıyım.

----------------------------------------------------------------------
P1-F  FURKAN: İŞ 1, GÖRÜŞ HATTI DALINI MAIN'E HAZIRLA (Aşama 0, hedef 23 Kasım)
----------------------------------------------------------------------
CLAUDE.md'yi oku. feature/line-of-sight-test dalındayım. Bu dalı main'e PR ile birleştirmeye hazırlamak istiyorum:
1. main'i bu dala merge et, çakışma varsa çöz.
2. data/raw/opencellid/286.csv.gz dosyasının SHA256'sını hesapla. data/data_manifest.csv'deki değerle (80d2456a... ile başlıyor) aynı mı, bana söyle. Aynı değilse dur ve dosyayı Özkan'dan isteyeceğimi not et.
3. Aynıysa scripts/check_opencellid.py, scripts/build_grid.py ve scripts/los_demo.py'yi sırayla yeniden çalıştır. reports/checks/los_antalya.csv eskisiyle aynı mı, farkı tablo olarak göster.
4. data/data_manifest.csv'ye dokunma, main'deki halini al (git checkout main -- data/data_manifest.csv). Manifest temizliği ayrı bir PR'da yapıldı.
5. pytest -q çalıştır, hepsi geçmeli.
Her adımı ayrı commit yap. Push etmeden önce bana sor. Push'tan sonra PR açıklaması için kısa bir İngilizce metin yaz: ne eklendi, testler, Antalya sonucu (görünen/görünmeyen karolarda medyan hız ve p değeri).

----------------------------------------------------------------------
P2-Ö  ÖZKAN: İŞ 2, SCENE SINIFI (Aşama 1, hedef 25 Kasım)
----------------------------------------------------------------------
CLAUDE.md ve docs/scene_format.md'yi oku. main'den feature/scene-format dalını aç.
src/guvenli_rota/scene/ altında docs/scene_format.md'deki Python API'yi yaz (core.py, __init__.py):
- Scene.load(path), Scene.save(path): scene.json, terrain.tif, obstacles.geojson, observers.json, tasks.json, isteğe bağlı landcover.tif.
- Doğrulama: eksik dosya, eksik alan, format_version uyuşmazlığı, raster boyutu ile scene.json'daki width/height uyuşmazlığı, gözlemci ya da görev noktası sahne dışında. Her hata hangi dosyada ve hangi alanda olduğunu söylesin.
- surface(): terrain_is_surface false ise terrain + rasterleştirilmiş engel yükseklikleri (aynı hücrede birden çok engel varsa en yükseği), true ise terrain.
- obstacle_mask(), world_to_cell(x, y), cell_to_world(r, c).
- Engel rasterleştirmede rasterio.features.rasterize kullan, all_touched=False.
Testler (tests/test_scene.py): elle kurulan 20x20 küçük bir sahneyi kaydet-yükle, aynı kalmalı; iki terrain_is_surface durumunda surface() doğru; bozuk sahnede anlaşılır hata; world_to_cell ve cell_to_world birbirinin tersi.
CI'da rasterio ve shapely gerekiyorsa .github/workflows/tests.yml'deki pip install satırına ekle.
Küçük commitler at, pytest geçsin, push etmeden önce bana sor. PR açıklamasında diğerlerinin kullanacağı API'yi 5 satırlık bir örnekle göster.

----------------------------------------------------------------------
P3-İ  İKBAL: İŞ 3, SENTETİK SAHNE ÜRETECİ (Aşama 1-2, hedef 29 Kasım)
----------------------------------------------------------------------
CLAUDE.md ve docs/scene_format.md'yi oku. main'den feature/synthetic-scenes dalını aç.

Birinci kısım (Scene sınıfı main'e girmeden yapılabilir):
src/guvenli_rota/scene/synthetic.py içinde:
- make_terrain(kind, seed, size_m=3000, resolution_m=5): kind "flat" (çok hafif dalgalı ova) ve "hills" (birkaç Gauss tepesi + birkaç katmanlı gürültü, yükseklik farkı 50-150 m). Vakit kalırsa "valley" ve "urban".
- make_obstacles(terrain, seed, building_density, ...): dikdörtgen bina prizmaları (yükseklik 3-30 m), birkaç araç (yaklaşık 2x5 m, 1,5 m), binalar üst üste binmesin. shapely Polygon + height_m + kind.
- make_observers ve make_tasks: noktalar bina içinde olmasın; görevlerin başlangıç ve hedefi sahnenin karşı kenarlarına yakın.
- Aynı seed her zaman aynı sonucu versin (numpy Generator kullan, global random kullanma).
- Çözünürlük: araziyi önce 5 m'de üret, 10 ve 30 m'yi bundan ortalama alarak türet. Böylece aynı seed'in üç çözünürlüğü aynı dünyayı temsil eder.

İkinci kısım (Scene main'e girdikten sonra, git pull):
- make_scene(kind, seed, resolution_m, building_density, n_observers, n_tasks) bir Scene döndürsün.
- scripts/make_synthetic_scenes.py: flat ve hills için seed 0-4, 5/10/30 m sahneleri data/scenes/ altına yazsın; her sahne için yukarıdan bakış görseli (arazi gölgelendirmesi, binalar, gözlemciler, görevler) reports/figures/synthetic/ altına.
Testler (tests/test_synthetic.py): aynı seed iki kez aynı sahneyi veriyor; farklı seed farklı; bina yoğunluğu istenen değerin ±%3'ü içinde; gözlemci ve görev noktaları bina içinde değil; 30 m arazi 5 m arazinin blok ortalaması.
Küçük commitler at, pytest geçsin, push etmeden önce bana sor.

----------------------------------------------------------------------
P4-F  FURKAN: İŞ 4, GÖZLEMCİ GÖRÜNÜRLÜĞÜ (Aşama 1-2, hedef 29 Kasım)
----------------------------------------------------------------------
CLAUDE.md ve docs/scene_format.md'yi oku. İş 1 main'e birleşti, git pull yaptım. main'den feature/observer-visibility dalını aç.
src/guvenli_rota/visibility/observer.py içinde connectivity/line_of_sight.py'deki line_of_sight fonksiyonunu kullanarak (kopyalama, import et) şunları yaz:
- observer_viewshed(surface, observer, cell_size, origin, time="day", target_height=1.7): bir gözlemcinin gördüğü hücreler (bool dizi). Göz yüksekliği, gündüz/gece menzili (range_day_m / range_night_m), görüş açısı fov_deg ve bakış yönü heading_deg (0 = kuzey, saat yönünde) hesaba katılsın.
- visibility_cost(surface, observers, cell_size, origin, time="day", weights=None): her hücreyi gören gözlemcilerin ağırlıklı toplamı (float dizi). Engel hücrelerinin kendisi için değer NaN değil 0 olsun, engel maskesini rota tarafı ayrıca kullanacak.
- Gözlemci kendi hücresi ve hemen yanı her zaman görünür sayılsın.
- Hız: 3 km x 3 km sahne 10 m'de (300x300) 5 gözlemci için kaç saniye sürüyor, ölç ve docstring'e yaz.
Testler (tests/test_observer_visibility.py), elle doğrulanabilir küçük dizilerle:
- Düz zeminde 360° gözlemci menzil içindeki her hücreyi görür, menzil dışını görmez.
- 90° görüş açısında, kuzeye bakan gözlemci güneydeki hücreleri görmez.
- Gözlemciyle hedef arasına yüksek bir duvar koyunca duvarın arkası görünmez.
- Gece menzili kısa olduğunda görünen hücre sayısı azalır.
- İki gözlemcinin görünürlük maliyeti, tek tek maliyetlerin toplamına eşit.
Küçük commitler at, pytest geçsin, push etmeden önce bana sor.

----------------------------------------------------------------------
P5-Fe  FEYİZ: İŞ 5, GERÇEK VERİDEN SAHNE (Aşama 1-2, hedef 29 Kasım)
----------------------------------------------------------------------
CLAUDE.md ve docs/scene_format.md'yi oku. main'den feature/real-scene-converter dalını aç.

Birinci kısım (Scene sınıfı main'e girmeden yapılabilir):
OSM pbf'ten Antalya bölgesi (config/regions.yaml) bina tabanlarını EPSG:32636'da çıkar. Senin yazdığın scripts/build_buildings.py'deki okuma kodunu yeniden kullan, kopyalama. Her bina için yükseklik: height etiketi varsa o; yoksa building:levels x 3 m; ikisi de yoksa varsayılan 6 m. height_source alanını doldur (osm_height, osm_levels, default). Kaç binanın hangi kaynaktan yükseklik aldığını reports/checks/real_scene_antalya.csv'ye yaz.

İkinci kısım (Scene main'e girdikten sonra, git pull):
src/guvenli_rota/scene/converter.py ve scripts/build_real_scene.py ile Antalya için iki sahne üret, data/scenes/ altına:
- antalya_dem: terrain.tif = ortak 30 m ızgaradaki Copernicus DEM, terrain_is_surface = true. obstacles.geojson'a binaları yaz ama surface'a eklenmez (DEM zaten bina tepelerini içeriyor).
- antalya_dem_buildings: bina hücrelerinde DEM'i komşu binasız hücrelerden yumuşat (ya da en düşük komşu değeri kullan), binaları prizma olarak ekle, terrain_is_surface = false. Hangi yöntemi seçtiğini ve nedenini docstring'e yaz.
- landcover.tif: WorldCover sınıfları aynı ızgarada.
- observers.json: elle seçilmiş 3 gözlemci (biri yüksek bir noktada 10 m kule, ikisi yerde 1,7 m). tasks.json: 5 görev. Noktalar bölge içinde ve bina dışında olsun, nasıl seçtiğini yaz.
Testler: iki sahne Scene.load ile yükleniyor; bina hücre oranı reports/checks/buildings.csv'deki değerle uyumlu (farkı yaz); antalya_dem_buildings'in bina dışındaki hücrelerinde surface ile DEM aynı.
Küçük commitler at, pytest geçsin, push etmeden önce bana sor.

----------------------------------------------------------------------
P5b-Fe  FEYİZ: GÖREV SETİ (Aşama 3)
----------------------------------------------------------------------
CLAUDE.md'yi oku. feature/real-scene-tasks dalını aç. Antalya sahneleri için tasks.json'ı genişlet: yaya ve araç modu, gündüz ve gece, toplam 20 görev. Araç görevleri için başlangıç ve hedef bir OSM yolu üzerinde olsun. Görev noktalarını seed ile tekrarlanabilir biçimde üreten bir fonksiyon yaz (elle seçmek yerine), kuralı docstring'e yaz. Test: aynı seed aynı görevleri verir, noktalar bina dışında, araç noktaları yol hücresinde. Push etmeden önce bana sor.

----------------------------------------------------------------------
P6-İ  İKBAL: İŞ 6, GÖRÜNÜRLÜK MALİYETİYLE A* (Aşama 3, hedef 2 Aralık)
----------------------------------------------------------------------
CLAUDE.md'yi oku. main'den feature/astar-visibility dalını aç. src/guvenli_rota/routing/astar.py'yi bozmadan genişlet:
- astar(...)'a isteğe bağlı visibility_cost (float dizi), w_vis (varsayılan 0) ve blocked (bool dizi, bina hücreleri) parametreleri ekle.
- Hücre çarpanı: slope_multiplier + w_vis * visibility_cost. w_vis = 0 ve blocked yokken sonuçlar eskisiyle birebir aynı olmalı, mevcut 34 test hiç değişmeden geçmeli.
- Sezgisel fonksiyonun hâlâ aşırı tahmin etmediğini (admissible) docstring'de açıkla.
- AStarResult'a rota boyunca toplam görünürlük maliyetini ve görünür hücre sayısını ekle.
Testler: tek gözlemcili küçük ızgarada w_vis büyüdükçe rotanın görünür hücre sayısı azalır (artmaz); aynı maliyet ızgarasında NetworkX ile aynı toplam maliyet; blocked hücreye hiç girilmez; tamamen kapalı hedefte "bulunamadı" döner.
Visibility modülü main'de değilse elle yazılmış küçük bir visibility_cost dizisiyle test et.
Küçük commitler at, pytest geçsin, push etmeden önce bana sor.

----------------------------------------------------------------------
P7-Ö  ÖZKAN: İŞ 7, UÇTAN UCA DEMO (Aşama 4, hedef 4 Aralık)
----------------------------------------------------------------------
CLAUDE.md'yi oku. İş 3, 4, 5 ve 6 main'de, git pull yaptım. main'den feature/unseen-route-demo dalını aç.
scripts/demo_unseen_route.py:
- Bir sentetik "hills" sahnesi (seed 0, 10 m) ve antalya_dem_buildings sahnesi için Scene.load, surface, visibility_cost (gündüz).
- Aynı görev için en kısa rota (w_vis = 0) ve görünmeyen rota (w_vis birkaç değer, örneğin 0,5 / 2 / 5).
- Tek bir şekil: arazi gölgelendirmesi, binalar, gözlemciler ve görüş alanları, rotalar. reports/figures/demo_unseen_<sahne>.png.
- Tablo: rota uzunluğu (m), uzunluk artışı (%), görünür kalınan yol oranı (%), hesaplama süresi. reports/checks/demo_unseen.csv.
Bunu tek komutla çalışacak şekilde yaz ve README'ye "Demo" bölümü olarak ekle. Push etmeden önce bana sor.

----------------------------------------------------------------------
P8  ÖZKAN + FURKAN: İŞ 8, İLK DENEY (Aşama 4, hedef 6 Aralık)
----------------------------------------------------------------------
(Güncel hali docs/proje_durumu.md 7.2'de.)
CLAUDE.md'yi oku. main'den feature/exp-visibility dalını aç.
scripts/exp_visibility.py:
- "hills" tipi, seed 0-4, 5/10/30 m. Her sahnede 10 görev.
- Her görev için en kısa rota ve görünmeyen rota (w_vis sabit, değeri argümanla verilsin).
- Görünür kalınan yol oranını iki şekilde ölç: rotanın kendi çözünürlüğündeki görünürlükle (planlayıcının tahmini) ve aynı seed'in 5 m sahnesindeki görünürlükle (referans). İkisi arasındaki farkı yaz; 30 m'nin ne kadar hata yaptığı buradan görülecek.
- Çıktı: reports/checks/exp_visibility.csv (her satır bir görev) ve reports/checks/exp_visibility_summary.csv (çözünürlük başına medyan ve çeyrekler).
- Özet için Spearman korelasyonu (tahmin ile referans) ve eşleştirilmiş Wilcoxon testi (en kısa ile görünmeyen rota) hesapla, p değerlerini yaz. Sonuç zayıf çıkarsa da olduğu gibi yaz.
- Toplam çalışma süresini ölç; 10 dakikayı geçerse görev sayısını argümanla küçültülebilir yap.
Push etmeden önce bana sor.

----------------------------------------------------------------------
P9-Ö  ÖZKAN: İŞ 9, CI, README VE RAPOR PLANI (Aşama 2 ve 4, hedef 6 Aralık)
----------------------------------------------------------------------
CLAUDE.md'yi oku. main'den feature/docs-meeting5 dalını aç.
1. GitHub Actions son çalışmalarının durumunu kontrol etmenin yolunu bana söyle; CI'da kurulmayan bir bağımlılık yüzünden atlanan test var mı, bak.
2. README.md: Status bölümünü güncelle, Demo ve Experiments bölümlerini ekle, "Team and contributions" tablosu ekle (her kişi, sorumlu olduğu modüller, PR numaraları). AI use bölümünü koru.
3. docs/final_report_outline.md: final rapor başlıkları (İngilizce), her başlığın altında 2-3 maddelik içerik notu ve sorumlu kişi. Başlıklar: Abstract, Introduction and problem, Related work, Requirements, System design (scene format, visibility, routing), Data, Experiments and results, Discussion and limitations, Plan for Senior Design II, AI use statement, References.
4. docs/presentation_plan.md: 10-12 dakikalık sunumun akışı, kim hangi kısmı anlatacak, demoda ne gösterilecek.
Push etmeden önce bana sor.

----------------------------------------------------------------------
P10-F  FURKAN: İŞ 10, IŞIN İZLEMEYLE ZEMİN GERÇEĞİ (Aşama 3, yetişirse)
----------------------------------------------------------------------
CLAUDE.md ve docs/scene_format.md'yi oku. main'den feature/ground-truth-raycast dalını aç.
src/guvenli_rota/visibility/ground_truth.py:
- Bir sentetik sahneyi üçgen ağa çevir (arazi ızgarası + bina prizmaları). trimesh kullan; ray hızlandırma için embree kuruluysa onu, değilse trimesh'in varsayılanını kullan.
- point_visible(scene, observer, points): gözlemcinin gözünden her noktaya (yerden 1,7 m) ışın at, arada üçgen varsa görünmez.
- route_visibility(scene, observers, route_xy, step_m=1.0): rota üzerinde 1 m aralıklı noktalarda görünür kalınan yol oranı.
Testler: düz zemin + tek duvar sahnesinde sonucu elle bilinen değerle karşılaştır; ızgara tabanlı observer_viewshed ile 5 m'lik sentetik sahnede çoğu noktada uyuşuyor.
3 km x 3 km sahnede 10 km'lik rota için süreyi ölç. 5. görüşmeye yetişmezse yapılan kısmı ve kalan işi PR açıklamasına yaz. Push etmeden önce bana sor.

----------------------------------------------------------------------
P11-İFe  İKBAL + FEYİZ: ENTEGRASYON TESTLERİ (Aşama 4)
----------------------------------------------------------------------
CLAUDE.md'yi oku. main'den feature/integration-tests dalını aç. tests/test_integration.py: küçük bir sentetik sahne üret (Scene), görünürlük maliyetini hesapla, en kısa ve görünmeyen rotayı bul. Şunları kontrol et: iki rota da başlangıç ve hedefi bağlıyor, bina hücresine girmiyor, görünmeyen rotanın görünür hücre sayısı en kısanınkinden fazla değil; sahne kaydet-yükle sonrası aynı rota çıkıyor. Testin CI'da 30 saniyeden kısa sürmesi için sahneyi küçük tut. Bulduğun hataları ilgili kişinin dalına değil, ayrı bir issue olarak yaz (başlık + nasıl tekrarlanır). Push etmeden önce bana sor.

----------------------------------------------------------------------
P12-H  HERKES: FİNAL RAPOR BÖLÜMÜ (Aşama 5)
----------------------------------------------------------------------
CLAUDE.md ve docs/final_report_outline.md'yi oku. Bana atanmış bölüm(ler): <buraya yaz>. Bu bölümü docs/final_report/<bölüm_adı>.md olarak İngilizce yaz. Sadece repodaki kodda ve reports/ altındaki sonuçlarda olan bilgiyi kullan, sayı uydurma; her sayının hangi dosyadan geldiğini yorum olarak not et. Şekil gerekiyorsa reports/figures/'daki mevcut şekilleri kullan. Abartılı ifadeler kullanma, sonucun zayıf olduğu yerde zayıf olduğunu yaz. Yapay zekâ kullanımını AI use bölümü için bana bir iki cümleyle özetle. Push etmeden önce bana sor.

----------------------------------------------------------------------
P13-Ö  ÖZKAN: RAPORU VE REPOYU TOPARLA (Aşama 5)
----------------------------------------------------------------------
CLAUDE.md'yi oku. docs/final_report/ altındaki bölümleri tek bir docs/final_report.md'de birleştir, tutarsız terimleri ve tekrarları düzelt, her sayının reports/ altındaki dosyalarla aynı olduğunu kontrol et ve farklı olanları listele. README'nin baştan sona güncel olduğunu, kurulum ve demo komutlarının temiz bir klonda çalıştığını kontrol et. Kimsenin token'ı ya da .env dosyası geçmiş commitlerde yok mu, git log ile tara. Sonra v0.1-cse491 etiketi için öneri yap. Push etmeden önce bana sor.

----------------------------------------------------------------------
P14-H  HERKES: SUNUM VE SENIOR DESIGN II PLANI (Aşama 6)
----------------------------------------------------------------------
CLAUDE.md, docs/presentation_plan.md ve docs/final_report.md'yi oku. Benim sunumda anlatacağım kısım: <buraya yaz>. Bu kısım için 3-4 slaytlık içerik (başlık + 3 madde + hangi şekil) ve konuşma notu yaz. Jüri bu kısımla ilgili ne sorabilir, 5 soru ve kısa cevaplarını çıkar. Senior Design II planına benim modülüm için 3 madde öner (NAMOA*, NSGA-II, dil modeliyle gerekçe, arayüz, ışın izleme). Dosyaya yazma, bana göster.

----------------------------------------------------------------------
P15-FFe  FURKAN + FEYİZ: İŞ 12, GÖZLEMCİ KALDIRMA SEÇENEĞİ, EK ÖZELLİK (hedef 9 Aralık)
----------------------------------------------------------------------
CLAUDE.md'yi, docs/proje_durumu.md'yi, routing/astar.py ve routing/scene_route.py'yi oku. main'den feature/observer-removal dalını aç. Danışmanın önerisi: isteğe bağlı bir modda rota, yol üstündeki bir gözlemciye ulaştığında o gözlemci kaldırılabilir ve o noktadan sonra onun görüşü maliyete katılmaz. Bunu routing/observer_removal.py içinde, astar.py'yi değiştirmeden yaz:
- Gözlemci başına ayrı görünürlük katmanı hesapla (visibility_cost'u tek gözlemciyle çağırarak); toplam katman bunların toplamı.
- Katmanlı arama: durum (satır, sütun, k). k = 0 hiçbir gözlemci kaldırılmamış, k = i ise i. gözlemci kaldırılmış. k = 0 katmanında görünürlük tüm gözlemcilerin toplamı, k = i katmanında i. gözlemci hariç toplam.
- Katman geçişi: k = 0'dan k = i'ye yalnızca i. gözlemcinin hücresinde ya da 8 komşusundan birinde geçilir. Geçişin isteğe bağlı bir süre bedeli olsun (removal_cost_s, varsayılan 0). Gözlemciye yaklaşırken onun görüşü hâlâ sayılır.
- En fazla bir gözlemci kaldırılır (max_removals = 1). Kodu daha fazlasına genişletilebilir yaz ama şimdilik 1 ile sınırla.
- Sezgisel fonksiyon astar.py'deki gibi kabul edilebilir (admissible) olsun: tüm katmanlardaki en küçük çarpanı kullan; bunu docstring'de açıkla.
- plan_with_removal(scene, task, w_vis, visibility_layers, removal_cost_s=0) şunları döndürsün: yol, kaldırılan gözlemcinin kimliği (yoksa None), kaldırmanın yapıldığı adım, toplam maliyet, gözlemci kaldırılmadan bulunan görünmeyen rotaya göre uzunluk ve görünürlük farkı.
- scripts/demo_observer_removal.py: demodaki sentetik sahne (hills, seed 4, 10 m, building_density 0.02, 4 gözlemci, T3) için üç rotayı tek şekilde göster: en hızlı (w_vis = 0), görünmeyen (w_vis = 5), gözlemci kaldırmalı (w_vis = 5). Kaldırılan gözlemciyi farklı işaretle, kaldırmanın olduğu noktayı göster, görünür alanı kaldırma öncesi ve sonrası için ayrı tonla çiz. Tablo: reports/checks/demo_observer_removal.csv. Şekil: reports/figures/demo_observer_removal.png.
Testler (tests/test_observer_removal.py), elle doğrulanabilir küçük ızgaralarla:
- Hiç gözlemci yoksa ya da removal_cost_s çok büyükse sonuç plan_task ile aynı.
- Tek gözlemcinin koridoru tamamen gördüğü bir ızgarada kaldırmalı rota daha kısa ve kaldırma noktasından sonra görünür hücre sayısı 0.
- Kaldırma yalnızca gözlemcinin hücresinde ya da komşusunda gerçekleşiyor.
- Toplam maliyet hiçbir zaman gözlemci kaldırılmadan bulunan rotanın maliyetinden büyük değil (kaldırma isteğe bağlı olduğu için).
Ek özellik kuralı: bu seçenek ana akıştan bağımsız ve gerekirse çıkarılabilir olmalı. Yalnızca yeni dosyalara yaz (routing/observer_removal.py, tests/test_observer_removal.py, scripts/demo_observer_removal.py ve çıktıları). Mevcut modülleri (astar.py, scene_route.py, observer.py, synthetic.py, routing/__init__.py, demo_unseen_route.py, exp_visibility.py) değiştirme; onlar bu modülü import etmesin. Bu dosyalar silinince pytest yine geçmeli. PR açıklamasına "extra feature, removable by deleting these files" diye dosya listesini yaz.
Kod Furkan'ın görünürlük modülünü ve İkbal'in scene_route'unu kullanmalı, kopyalamamalı. Belgelerde "kaldırma" ya da "devre dışı bırakma" de. Küçük commitler at, pytest geçsin, push etmeden önce bana sor. PR açıklamasında Claude satırı olmasın.

----------------------------------------------------------------------
P16-İFe  İKBAL + FEYİZ: İŞ 11, SENARYO AYARLARI VE ANTALYA GÖZLEMCİLERİ (hedef 4 Aralık)
----------------------------------------------------------------------
CLAUDE.md ve docs/proje_durumu.md'yi oku. main'den feature/scenario-settings dalını aç.
İkbal (scene/synthetic.py):
- make_observers'a min_spacing_m (varsayılan 1000) ekle: gözlemciler birbirine bundan yakın olmasın. Yer bulunamazsa açık bir hata ver.
- make_scene'e tower_fraction (varsayılan 0) ekle: gözlemcilerin bu oranı 10 m göz yüksekliğinde kule gözlemcisi olsun, gerisi 1,7 m.
- min_spacing_m varsayılanı aynı seed'den üretilen sahneleri değiştirecek. Bunu PR açıklamasında açıkça yaz; demo ve deney betiklerinin yeniden çalıştırılması gerekeceğini belirt.
- Testler: gözlemciler arası en küçük mesafe min_spacing_m'den büyük; tower_fraction = 0,5 ile gözlemcilerin yarısı 10 m; aynı seed hâlâ aynı sahneyi veriyor.
Feyiz (scripts/build_real_scene.py):
- G1'i platonun güney kenarına, aşağıdaki şehri ve görev rotalarını görebileceği bir noktaya taşı; G2 ve G3'ü de görevlerin geçtiği yolların yakınına koy. Seçim kuralını docstring'e yaz.
- Artık gereksiz olan uyarı filtresini (34-35. satırlar) kaldır.
- Sahneleri yeniden üret, real_scene_antalya.png şeklini güncelle.
Birlikte (tests/test_integration.py): küçük bir sentetik sahne üret, scene_visibility ile görünürlüğü hesapla, plan_task ile en hızlı ve görünmeyen rotayı bul. İki rota da başlangıcı hedefe bağlıyor, bina hücresine girmiyor, görünmeyen rotanın görünür hücre sayısı en hızlınınkinden fazla değil, sahne kaydet-yükle sonrası aynı rota çıkıyor. CI'da 30 saniyeden kısa sürsün.
Küçük commitler at, pytest geçsin, push etmeden önce bana sor. PR açıklamasında Claude satırı olmasın.

======================================================================
FİNAL TESLİMİ İÇİN YENİ PROMPTLAR (14.12.2026)
======================================================================
İş dağılımı ve sıra: ekip klasöründeki 00_genel_durum.txt ve docs/proje_durumu.md. P14-H aynen geçerli;
her üyenin kısımları docs/presentation_plan.md'de (İkbal 4 ve 6, Furkan 5 ve 8, Feyiz 3 ve 9, Özkan 1, 2 ve 7).

----------------------------------------------------------------------
P17-İ  İKBAL: RAPOR 3.1, 5.3 VE 7.1-7.2
----------------------------------------------------------------------
CLAUDE.md, docs/proje_durumu.md ve docs/final_report_outline.md'yi oku. Yazım biçimi için docs/final_report/05_0_architecture.md, 05_1_scene_format.md ve 08_experiments.md'ye bak: kısa cümleler, abartı yok, her sayının ve iddianın altında hangi dosyadan geldiğini söyleyen bir <!-- kaynak --> yorumu. Rapor İngilizce. git checkout main, git pull, sonra feature/report-routing dalını aç.

1) docs/final_report/05_3_routing.md dosyasını yaz. İlk satır tam olarak "## 5.3 Routing" olsun. src/guvenli_rota/routing/astar.py, routing/scene_route.py, tests/test_astar.py, tests/test_astar_visibility.py ve tests/test_scene_route.py'yi oku ve yalnız koddan anlat:
   - 8 komşulu ızgara, çaprazda köşe kesme yasağı, en büyük eğim (DEFAULT_MAX_SLOPE_DEG = 30), geçilmez hücreler.
   - Maliyet modeli: multiplier = 1 + slope/SLOPE_SCALE_DEG + w_vis * visibility, kenar maliyeti = mesafe * (m_a + m_b) / 2. SLOPE_SCALE_DEG = 10'un anlamını bir cümleyle söyle (10° eğim maliyeti iki katına çıkarır).
   - Sezgisel fonksiyon: Öklid mesafesi x en küçük çarpan; neden kabul edilebilir (admissible) olduğu, astar.py docstring'indeki gerekçeyle.
   - w_vis = 0 en hızlı rota (fastest, "shortest" deme), w_vis = 5 görünmeyen rota. 5'in nereden geldiğini kodda ya da docs/proje_durumu.md'de ara; gerekçe yazılı değilse "chosen by hand" de, gerekçe uydurma.
   - AStarResult alanları (path, cost, visibility_cost, visible_cells, expanded) ve neyi ölçtükleri.
   - scene_route: eğim zemin araziden hesaplanıyor, binalar geçilmez, görünürlük katmanı bir kez hesaplanıp tüm görevlerde kullanılıyor; sentetik ve gerçek sahne aynı fonksiyondan geçiyor (RQ3).
   - Bir tablo: parametre | değer | koddaki yeri.
   - Sınırlılıklar: araç modu planlayıcıda henüz kullanılmıyor (Antalya'daki araç görevleri yaya gibi planlanıyor); tek ağırlıklı toplam, Pareto kümesi Senior Design II'de (bölüm 10).
   - 5.0'da genel mimari var; tekrar etme, gerekirse "section 5.0" diye atıf yap.

2) docs/final_report/03_1_routing.md dosyasını yaz. İlk satırlar: "# 3. Related work", bir iki cümlelik giriş (bu bölüm rota planlama ve görünürlük üzerine iki kısımdan oluşuyor), sonra "## 3.1 Route planning and comparable route planners".
   - A* (Hart et al., 1968), NAMOA* (Mandow & Pérez de la Cruz, 2005), NSGA-II (Deb et al., 2002), Taşar & Karakaya (2025): künyeleri docs/final_report/12_references.md'de zaten var, oradan al.
   - Benzer sistemler (dersin istediği "review of comparable systems"):
     a) yol ağı rota planlayıcıları: OSRM, GraphHopper, Valhalla;
     b) GIS'te en düşük maliyetli yol araçları: GRASS GIS r.cost ve r.walk, ArcGIS Pro Cost Distance / Optimal Path;
     c) görünmeden hareket üzerine çalışmalar (covert / stealth / visibility-aware path planning).
     Her biri için: ne yapıyor, bizim problem için neyi eksik (örneğin gözlemci modeli yok, görünürlük rotanın maliyetine girmiyor, zemin gerçeğiyle sınanmıyor), biz ondan ne aldık ya da neden kullanmadık. Yalnız resmi belgede gördüğün özellikleri ve eksikleri yaz; her aracın belge bağlantısını kaynak yorumuna koy.
     c) için 2-4 aday yayın bul, künyelerini DOI/Crossref ile doğrula ve önce bana göster; hangilerinin girdiğine birlikte karar verelim. Doğrulayamadığın yayını kullanma.
   - Sonda küçük bir karşılaştırma tablosu: sistem | ne üzerinde arar | maliyet | gözlemci görünürlüğü | birden çok ölçüt / Pareto | açık kaynak. Son satır "This project".

3) Yalnız PR #42 main'e girdiyse (git log origin/main --oneline | grep -i task ile ya da GitHub'dan bak), değilse bu adımı atla ve PR açıklamasına yaz:
   - git mv docs/final_report/07_reproducibility.md docs/final_report/07_3_reproducibility.md. İlk satırı "## 7.3 Reproducibility" yap; içeriğe dokunma (Feyiz'in yazısı).
   - docs/final_report/07_1_implementation.md: "# 7. Implementation", sonra "## 7.1 Package layout and scripts" (paket klasörleri ve her modülün bir cümlelik görevi; betiklerin grupları: Phase 0 indirme ve kontrol, ızgara ve sahne üretimi, demo ve deney, rapor birleştirme) ve "## 7.2 Testing" (test dosyaları ve neyi sınadıkları, tests/test_integration.py, CI'da hangi paketlerin kurulduğu (.github/workflows/tests.yml), pandas ve matplotlib'in fonksiyon içinde import edilme kuralı ve nedeni, Antalya sahnesi yoksa atlanan testler, güncel "pytest -q" sayısı ve tarihi).

4) 12_references.md'ye dokunma. Kullandığın her yayını, dosyanın sonuna şu biçimde bir yorum olarak tam APA künyesiyle yaz: <!-- REFERENCES for section 12: ... -->. Taşımayı ben yapacağım; böylece aynı dosyada çakışma olmaz.

5) python scripts/build_report.py çalıştır. "sections without a file yet" listesinde 3 ve 5.3 kalmamalı, senin başlıkların doğru düzeyde görünmeli (# 3., ## 3.1, ## 5.3). pytest -q geçsin.

Küçük commitler at, mesajlar İngilizce ve kısa. Push etmeden önce bana sor. PR açıklamasında Claude, "Generated with" ya da Co-Authored-By satırı olmasın. PR'a reviewer olarak Furkan'ı ekle; kendi PR'ını birleştirme, Özkan birleştirecek.

----------------------------------------------------------------------
P18-F  FURKAN: RAPOR 5.2, 8.6, 9.2 VE 3.2
----------------------------------------------------------------------
CLAUDE.md, docs/proje_durumu.md ve docs/final_report_outline.md'yi oku. Yazım biçimi için docs/final_report/05_0_architecture.md, 05_1_scene_format.md ve 08_experiments.md'ye bak: kısa cümleler, abartı yok, her sayının ve iddianın altında hangi dosyadan geldiğini söyleyen bir <!-- kaynak --> yorumu. Rapor İngilizce. git checkout main, git pull, sonra feature/report-visibility dalını aç.

1) docs/final_report/05_2_visibility.md dosyasını yaz. İlk satır tam olarak "## 5.2 Visibility" olsun. src/guvenli_rota/connectivity/line_of_sight.py, visibility/observer.py, visibility/ground_truth.py, routing/scene_route.py (scene_visibility) ve testlerini oku, yalnız koddan anlat:
   - Görüş hattı: yüzey rasteri üzerinde profil, örnekleme yöntemi (bilinear), yer eğriliği ve kırılma düzeltmesi varsa değeri, göz ve hedef yüksekliği (DEFAULT_TARGET_HEIGHT_M = 1.7).
   - Gözlemci modeli: gündüz ve gece menzili, görüş açısı ve yönü, göz yüksekliği, kule gözlemcisi (10 m).
   - Görünürlük maliyet katmanı: gözlemcilerden nasıl toplandığı (sayı mı, ağırlıklı toplam mı, weights parametresi), bina hücrelerinin nasıl ele alındığı.
   - Hız: docstring'lerde ölçülmüş süreler varsa, ölçüldükleri koşulla birlikte.
   - "### Ray-traced ground truth" alt başlığı: arazi mesh'i, her bina tam prizma, Embree (embreex) ve yedek arka uç, rota boyunca 1 m örnekleme, bir örnek noktası en az bir gözlemciden açık ışın varsa görünür. Neden ızgaradan bağımsız bir referans sayıldığı ve sınırı (arazisi 5 m ızgara). Embree'li ve Embree'siz süre: scripts/exp_visibility.py ve ground_truth.py docstring'lerindeki ölçümler.
   - 5.0'da genel mimari var; tekrar etme, gerekirse "section 5.0" diye atıf yap.

2) docs/final_report/08_experiments.md, 8.6'daki "<!-- TBD (Furkan Şenol): ... -->" yorumu: 5 ve 10 m ızgaranın zemin gerçeğine göre görünürlüğü neden biraz az gösterdiğini bir paragrafta açıkla. Yorumdaki adaylar: hedef hücre merkezinde mi yoksa tam örnek noktasında mı, ızgara katmanında bina hücrelerinin 0 yapılması, prizma ile rasterleştirilmiş bina tabanı farkı. Önce koddan hangisinin gerçekten geçerli olduğunu bul ve yalnız onları yaz.
   - Kanıtın kod okumasıysa öyle yaz ("the grid layer sets ... to 0, which can only lower ..."), sayı uydurma.
   - Ölçerek göstermek istersen küçük bir betik yaz, çıktısını reports/checks/ altına koy, betiği de commit et ve sayının altına kaynak yorumu ekle.
   - Aynı bölümdeki "The cause has not been analysed yet." cümlesini yeni paragrafa atıf yapacak biçimde değiştir ve TBD yorumunu sil. 08_experiments.md'nin başka yerine dokunma (Özkan'ın bölümü).

3) Bölüm 9:
   - git mv docs/final_report/09_data_limitations.md docs/final_report/09_1_data.md. İlk satırı şu iki başlıkla değiştir: "# 9. Discussion and limitations", boş satır, "## 9.1 Data". İçeriğe dokunma (Feyiz'in yazısı).
   - docs/final_report/09_2_visibility_model.md: ilk satır "## 9.2 Visibility model and grid effects". Konular: sentetik sahnede zemin gerçeği var, gerçek sahnede yok, bu yüzden gerçek veride görünürlük açık veriyle doğrulanamıyor; 30 m'de küçük binaların kaybolması ve görünürlüğün abartılması (8.6'daki sayılar, kaynak yorumuyla); ışın izlemenin arazisinin 5 m ızgara olması; ağaç yok, görünürlük ikili (algılama olasılığı yok), gece yalnız menzil kısalıyor. Sayıları 08_experiments.md ve reports/checks/exp_visibility_summary.csv'den al.

4) docs/final_report/03_2_visibility.md: ilk satır "## 3.2 Visibility, viewshed and comparable GIS tools". (3. bölümün "# 3. Related work" başlığı İkbal'in 03_1 dosyasında; sen yazma.)
   - DEM üzerinde viewshed hesaplama yöntemleri (R3, R2, XDraw; tarama/sweep tabanlı yöntemler), DEM çözünürlüğünün ve DEM hatasının viewshed'e etkisi (H4'ün arka planı), olasılıksal viewshed.
   - Benzer araçlar: GRASS GIS r.viewshed, QGIS Visibility Analysis eklentisi, ArcGIS Pro Viewshed / Viewshed 2 / Geodesic Viewshed. Her biri ne yapıyor, bizim için neyi eksik, neden kendi uygulamamızı yazdık. Gerekçe 5.0'daki "Technology choices" tablosuyla çelişmesin, ona atıf yap. Yalnız resmi belgede gördüğün özellikleri yaz, belge bağlantısını kaynak yorumuna koy.
   - Sonda küçük bir karşılaştırma tablosu: araç ya da yöntem | girdi | gözlemci ayarları (menzil, açı, yükseklik) | çıktı | rota planlamaya bağlı mı | açık kaynak. Son satır "This project".
   - Her yayının künyesini DOI/Crossref ile doğrula; doğrulayamadığını kullanma. Aday listeni yazmadan önce bana göster.

5) 12_references.md'ye dokunma. Kullandığın her yayını, kendi dosyanın sonuna şu biçimde bir yorum olarak tam APA künyesiyle yaz: <!-- REFERENCES for section 12: ... -->. Taşımayı ve 12'deki senin TBD'ni kapatmayı ben yapacağım; böylece aynı dosyada çakışma olmaz.

6) python scripts/build_report.py çalıştır. "sections without a file yet" listesinde 5.2 kalmamalı (3, İkbal'in dosyası da girince kalkar), 08_experiments.md'deki TBD satırı listeden çıkmalı, başlıklar doğru düzeyde görünmeli. pytest -q geçsin.

Küçük commitler at, mesajlar İngilizce ve kısa. Push etmeden önce bana sor. PR açıklamasında Claude, "Generated with" ya da Co-Authored-By satırı olmasın. PR'a reviewer olarak İkbal'i ekle; kendi PR'ını birleştirme, Özkan birleştirecek.

----------------------------------------------------------------------
P19-Fe  FEYİZ: TEMİZ KLON KONTROLÜ VE SAYI KONTROLÜ
----------------------------------------------------------------------
CLAUDE.md, docs/proje_durumu.md ve README.md'yi oku. Bu iş dosya değiştirmez ve commit gerektirmez; sonuçları bana göster.

1) Temiz klon kontrolü:
   - OneDrive dışında yeni bir klasöre (örneğin C:\temp\gr-clone) repoyu git clone ile klonla. Mevcut çalışma klasörüme ve onun .venv'ine dokunma.
   - README'nin "Setup" adımlarını yazıldığı gibi izle: yeni bir sanal ortam, pip install -r requirements.txt, pip install -e . . .env.example'ı .env'e kopyala ama içine token koyma.
   - Sonra sırayla çalıştır ve her birinin süresini ölç:
       pytest -q
       python scripts/make_synthetic_scenes.py
       python scripts/exp_visibility.py --seeds 0 --resolutions 30      (ışın izlemesiz, kısa)
       python scripts/build_report.py
       python scripts/demo_unseen_route.py                               (Antalya sahnesi olmadan ne diyor?)
   - Hiçbir veriyi indirme (özellikle OpenCelliD: günde 2 indirme sınırı var), data/ klasörünü kopyalama. Veri gerektiren adımlar çalışmazsa bu beklenen bir durum; verdiği mesajı not et.
   - Sonuç tablosu: README'deki komut | sonuç (çalıştı / hata / veri gerekiyor) | süre | not. Hata varsa tam hata metnini ve nasıl tekrarlandığını yaz. README'de eksik ya da yanlış bir adım görürsen (örneğin Windows'ta farklı çalışan bir komut) ayrıca listele.
   - Düzeltme yapma. README düzeltmelerini Özkan kendi PR'ında yapacak. İş bitince klon klasörünü silebilirsin.

2) Sayı kontrolü: git pull'dan sonra docs/final_report/ altındaki kendi bölümlerinde (06_data.md, 07_reproducibility.md ya da yeniden adlandırıldıysa 07_3_reproducibility.md, 09_data_limitations.md ya da 09_1_data.md, 05_4_observer_removal.md) geçen her sayıyı, kaynak yorumunda adı geçen reports/checks/ dosyasıyla karşılaştır. Tutmayanları listele: dosya | satır | rapordaki değer | CSV'deki değer | hangisi doğru. Dosyaya yazma, bana göster. Tutmayan varsa düzeltmeyi kendi dalında küçük bir PR ile yapabiliriz; önce bana sor.

----------------------------------------------------------------------
P20-H  HERKES: SAVUNMA HAZIRLIĞI
----------------------------------------------------------------------
CLAUDE.md'yi oku. Ders kuralı: sunumda her öğrenci kendi commit ettiği her satırı açıklayabilmeli. Yapay zekâ kullanımını beyan ettik, bu yüzden "onu Claude yazdı" cevabı kabul edilmez.
1) git log --author="<GitHub kullanıcı adım>" --name-only --oneline ile commit ettiğim dosyaları listele.
2) Her kod dosyası için en fazla yarım sayfa: ne işe yarıyor, ana fonksiyonlar, girdi ve çıktı, neden bu yöntem seçildi, alternatifi ne olurdu, testi neyi sınıyor.
3) Sonra bana sözlü sınav gibi, tek tek, 10 soru sor. En az biri bir kod satırını gösterip "bu satır ne yapıyor" olsun, biri "bunu değiştirsek ne olur", biri testlerle ilgili. Her sorudan sonra cevabımı bekle, değerlendir ve eksiğimi söyle.
4) Jürinin projeye genel sorabileceği 5 soru ve kısa cevaplar: neden sentetik sahne, neden 30 m yetmiyor, H4 ve H5 ne çıktı, gerçek veride doğruluğu nasıl biliyoruz, yapay zekâyı nasıl kullandık.
Dosyaya yazma, commit etme.

----------------------------------------------------------------------
P21-H  HERKES: 11.4 YAPAY ZEKÂ BEYANI (sonuç Özkan'a gönderilir, 11.4'e o ekler)
----------------------------------------------------------------------
CLAUDE.md'yi ve docs/final_report/11_ai_use.md'deki 11.4'ü oku. git log --author="<GitHub kullanıcı adım>" --oneline ile benim commitlerime bak. Özkan'ın beyanıyla aynı biçimde, benim için 1-2 cümlelik İngilizce bir taslak yaz: Claude Code'u ne için kullandım, neye kendim karar verdim, neyi kendim kontrol ettim. Yalnız commitlerde görünen işleri yaz, abartma. Ayrıca bu dönem Claude'un yanlış bir şey önerdiği ve benim yakaladığım bir örnek varsa (11.3 için), onu da bir cümleyle yaz. Dosyaya yazma, bana göster.
