# Presentation content: Feyiz Ali Bozkurt (parts 3 and 9)

Slide bullets in English, speaker notes in Turkish. Numbers match the report and the CSV files under
`reports/checks/`; the sources are listed under each slide.

## Slide 4, part 3: Data and real-data scenes (1:30)

Figure: `reports/figures/real_scene_antalya.png`

**Bullets**
- Phase 0: five open datasets, three 10 km x 10 km regions, one common 30 m grid
- Antalya in two variants: DEM only, and DEM + buildings (29,347 from OSM; 98 % have an assumed 6 m height)
- 3 observers placed to watch the fastest routes of T1-T5; 20 tasks (5 hand-picked, 15 generated with a fixed seed)

**Konuşma notu**

Önce açık verinin bu iş için yeterli olup olmadığına baktık. Beş veri setini üç bölgede denedik: Antalya'da kent çevresi, Saklıkent'te dağlık arazi, Konya'da ova. Yükseklik ve arazi örtüsü üç bölgede de eksiksiz. Mobil ölçüm verisi ise kent dışında çok seyrek. Bütün katmanları aynı 30 metrelik ızgaraya getirdik.

Solda bu veriden kurduğumuz Antalya sahnesi var. Çizgiler rota değil, görevlerin başlangıç ve varış noktalarını birleştiriyor. Biçimi sentetik sahnelerle aynı, bu yüzden aynı planlayıcı ikisinde de çalışıyor. Sahnenin iki hali var, çünkü yükseklik verisi çatıları zaten içeriyor; binaları doğrudan üstüne eklersek iki kez saymış oluruz. Birinci halde yüzey yalnız yükseklik verisinden geliyor. İkincisinde binaların altındaki zemini tahmin edip binaları blok olarak ekliyoruz. Binaların yüzde 98'inin yükseklik bilgisi yok, onlara 6 metre veriyoruz.

Sahnede üç gözlemci var: biri kulede, ikisi yerde. Onları rastgele değil, elle seçtiğimiz beş görevin en hızlı rotalarını çok görecek şekilde yerleştirdik. Yani bu bilerek zorlaştırılmış bir senaryo. Kalan on beş görevi sabit bir tohumla program üretti.

**Source:** report sections 6.1, 6.2, 6.4; `real_scene_antalya.csv`, `real_scene_antalya_scene.csv`,
`real_scene_antalya_tasks.csv`

## Slide 13, part 9: Observer removal and limitations (0:45)

Figure: `reports/figures/demo_observer_removal.png`

**Removal summary:** next to "+0.5 % length" add "vs. the unseen route" and "one task".

**Limitations**
- No ground truth for real scenes: Antalya shows that the code runs on real data, not how accurate its visibility is
- 30 m grid is coarse: mean absolute visibility error 7.07 pp, against 1.41 pp at 5 m (synthetic, 2 % buildings)
- Vehicle mode is not used by the planner yet: vehicle tasks are routed like pedestrian ones

**Konuşma notu**

(20 sn) Danışmanımızın önerisiyle isteğe bağlı bir mod ekledik: rota bir gözlemcinin yanına ulaşınca o gözlemci devre dışı kalıyor. Bu örnekte rota, görünmeyen rotadan yalnız yüzde yarım uzun; görünürlük yüzde 4,3'ten 1,5'e iniyor. Bu tek bir görev, genel sonuç değil.

(25 sn) Üç sınırımız var. Antalya'da görünürlüğün doğruluğunu ölçemiyoruz, çünkü karşılaştıracak zemin gerçeği yok. 30 metrelik ızgarada küçük binalar kayboluyor; seyrek binalı sentetik sahnelerde hata 5 metredekinin yaklaşık beş katı. Araç görevlerini de şimdilik yaya gibi planlıyoruz.

**Source:** report sections 5.4, 6.4, 8.6, 9; `demo_observer_removal.csv` (T3), `exp_visibility_summary.csv`
(`h4gt_mean_abs_diff_pp`)

## Slide 14, part 9: Senior Design II (0:45)

**Konuşma notu**

İkinci dönem altı iş paketimiz var. A'da tek rota yerine birbirine üstün gelmeyen rotaları, yani Pareto kümesini buluyoruz. B'de haberleşme bağlantısını üçüncü maliyet olarak ekliyoruz. C'de her rotanın sayılarını bir kanıt kaydında topluyor, "neden buradan geçmedi" sorusunu yanıtlıyoruz. D'de yerel bir dil modeli seçimi Türkçe açıklıyor; bir doğrulayıcı her sayıyı kontrol ediyor, tutmayan açıklama gösterilmiyor. E'de harita arayüzü var. F'de hepsini birleştirip deneyleri yapıyoruz. Bu plan taslak; dönem başında danışmanımızla kesinleştireceğiz.

(Vakit kalırsa) Danışmanımıza iki sorumuz da var: Seyrek bina mı daha gerçekçi, kuledeki gözlemci mi? Zemin gerçeği için kendi ışın izlememiz mi, hazır bir 3B oyun haritası mı?

**Source:** report sections 10.1 and 10.2

## Report section 11.4: AI use statement

- **Feyiz Ali Bozkurt:** Used Claude Code to write and test:
  - the OSM building layer and the real-data scene converter;
  - the two Antalya scenes with their observers, and the task generator;
  - the observer removal demo and my report sections (5.4, 6, 7.3 and the data part of 9).

  I read the changes before committing them and approved each push. The tests, the scene builds and the
  comparison of the report numbers with the CSV files were run with the tool on my own machine.
