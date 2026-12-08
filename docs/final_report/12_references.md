# 12. References

<!-- Owner: Özkan Damdelen (merges and formats). Each section owner adds the works they cite.
Sources: reference list of the CSE 491 proposal (docs/CSE491_Proposal_P46_Safe_Route_Planning.docx, local copy,
not in git; the 2209-A application has the same list), README "Attribution", data/data_manifest.csv (local),
reports/veri_fizibilite_raporu.md (DOIs), CLAUDE.md (dataset notes).
Style: APA 7, one alphabetical list per subsection. In the text, cite as (Author, year) or Author (year).
Entries marked [new] are not in the proposal; their authors, volume, issue and pages were checked against Crossref and DataCite on 08.12.2026. -->

## 12.1 Publications

An, Z., Wang, X., Baier, H., Chen, Z., Dubey, A., Johnson, T. T., Sprinkle, J., Mukhopadhyay, A., & Ma, M. (2025).
Combining LLMs with logic-based framework to explain MCTS. *Proceedings of the 24th International Conference on
Autonomous Agents and Multiagent Systems (AAMAS)*, extended abstract. https://doi.org/10.48550/arXiv.2505.00610

Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street
networks. *Computers, Environment and Urban Systems, 65*, 126-139.
https://doi.org/10.1016/j.compenvurbsys.2017.05.004 <!-- [new] Phase 0 road graphs, section 6 -->

Chakraborti, T., Sreedharan, S., & Kambhampati, S. (2020). The emerging landscape of explainable automated
planning & decision making. *Proceedings of the Twenty-Ninth International Joint Conference on Artificial
Intelligence (IJCAI-20)*, Survey Track. https://doi.org/10.24963/ijcai.2020/669

Deb, K., Pratap, A., Agarwal, S., & Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm:
NSGA-II. *IEEE Transactions on Evolutionary Computation, 6*(2), 182-197. https://doi.org/10.1109/4235.996017

Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost
paths. *IEEE Transactions on Systems Science and Cybernetics, 4*(2), 100-107.
https://doi.org/10.1109/TSSC.1968.300136

Jacovi, A., & Goldberg, Y. (2020). Towards faithfully interpretable NLP systems: How should we define and evaluate
faithfulness? *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics (ACL)*.
https://doi.org/10.48550/arXiv.2004.03685

Kambhampati, S., Valmeekam, K., Guan, L., Verma, M., Stechly, K., Bhambri, S., Saldyt, L., & Murthy, A. (2024).
Position: LLMs can't plan, but can help planning in LLM-modulo frameworks. *Proceedings of the 41st International
Conference on Machine Learning (ICML)*, PMLR 235. https://doi.org/10.48550/arXiv.2402.01817

Krarup, B., Krivic, S., Magazzeni, D., Long, D., Cashmore, M., & Smith, D. E. (2021). Contrastive explanations of
plans through model restrictions. *Journal of Artificial Intelligence Research, 72*, 533-612.
https://doi.org/10.1613/jair.1.12813

Mandow, L., & Pérez de la Cruz, J. L. (2005). A new approach to multiobjective A* search. *Proceedings of the 19th
International Joint Conference on Artificial Intelligence (IJCAI)*.

Spearman, C. (1904). The proof and measurement of association between two things. *The American Journal of
Psychology, 15*(1), 72-101. https://doi.org/10.2307/1412159 <!-- [new] H1 and H4, section 8 -->

Taşar, E., & Karakaya, S. (2025). Enhanced A*-based path planning for unmanned vehicles in complex terrains.
*ICNES 2025*, Siirt.
https://avesis.kocaeli.edu.tr/yayin/4cfd8784-114e-4473-93ca-d39fffb950e9/enhanced-a-based-path-planning-for-unmanned-vehicles-in-complex-terrains

Wald, I., Woop, S., Benthin, C., Johnson, G. S., & Ernst, M. (2014). Embree: A kernel framework for efficient CPU
ray tracing. *ACM Transactions on Graphics, 33*(4), Article 143. https://doi.org/10.1145/2601097.2601199
<!-- [new] ray-traced ground truth, sections 5.2 and 8 -->

Wilcoxon, F. (1945). Individual comparisons by ranking methods. *Biometrics Bulletin, 1*(6), 80-83.
https://doi.org/10.2307/3001968 <!-- [new] H5, section 8 -->

<!-- TBD (Furkan Şenol, section 3): line of sight and viewshed on elevation models, and the error a coarse grid
adds (background for H4). TBD (other section owners): any further works cited in sections 3, 5, 6, 7, 9, 10. -->

## 12.2 Datasets

The proposal cited the datasets by their AWS registry pages. Here they are cited by the exact release we used,
as recorded in `data/data_manifest.csv`. The attribution texts required by the licences are in the README
("Attribution").

European Space Agency. (2021). *Copernicus Digital Elevation Model GLO-30* (2021 release, AWS open data copy)
[Data set]. https://doi.org/10.5270/ESA-c5d3d65. Accessed October 2026. Contains modified Copernicus DEM data
© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European
Union and ESA.

Ookla. (2026). *Speedtest by Ookla global fixed and mobile network performance maps*, mobile tiles, 2024 Q1 to
2026 Q3 [Data set]. https://github.com/teamookla/ookla-open-data. Accessed October 2026. Licensed under
CC BY-NC-SA 4.0.

OpenStreetMap contributors. (2026). *OpenStreetMap data for Turkey*, Geofabrik extract `turkey-261001.osm.pbf`
[Data set]. https://download.geofabrik.de/europe/turkey.html. Accessed October 2026. Licensed under ODbL.

Unwired Labs. (2026). *OpenCelliD: Open database of cell towers*, MCC 286 file [Data set].
https://opencellid.org. Accessed October 2026. Licensed under CC BY-SA 4.0.

Zanaga, D., Van De Kerchove, R., Daems, D., De Keersmaecker, W., Brockmann, C., Kirches, G., Wevers, J., Cartus,
O., Santoro, M., Fritz, S., Lesiv, M., Herold, M., Tsendbazar, N.-E., Xu, P., Ramoino, F., & Arino, O. (2022).
*ESA WorldCover 10 m 2021 v200* [Data set]. Zenodo. https://doi.org/10.5281/zenodo.7254221. Licensed under
CC BY 4.0. <!-- [new] -->

## 12.3 Software

The main open-source libraries the code depends on (`requirements.txt`). They are listed here with a project
link, not as publications.

- NumPy, https://numpy.org; SciPy, https://scipy.org (statistical tests); NetworkX, https://networkx.org
- Rasterio, https://rasterio.readthedocs.io; GeoPandas, https://geopandas.org; Shapely, https://shapely.readthedocs.io;
  pyproj, https://pyproj4.github.io/pyproj
- OSMnx, https://osmnx.readthedocs.io; DuckDB, https://duckdb.org
- trimesh, https://trimesh.org; Embree through embreex, https://github.com/trimesh/embreex
- pytest, https://pytest.org
