# terra klima

Reconstitution de **terraklima.fr** dans sa version de juin 2023 : « Le blog de Marie-Léa Pouliquen » (Teacher's blog : Earth Sciences, Climate, Nature Journaling). L'ancien site tournait sous WordPress avec OceanWP et Elementor. Celui-ci est un site statique Jekyll, prévu pour être servi à l'adresse `https://www.marieleapouliquen.com/terraklima/`.

La mise en page reprend celle de 2023 : colonne de menu orange, barre noire, bandeau de titre vert en Rum Raisin, fond blanc dégradé vers le jaune, panneaux bleu et jaune, cartes vertes. Le logo de 2023 n'a pas été conservé ; il est remplacé par le globe de la plaquette Terra Klima de 2020.

## D'où vient le contenu

- **Pages et articles** : les captures Wayback du 10 juin 2023 (`archives_anciens_sites/2_TerraKlima_2021-2024/v5_2023-06`).
- **Fiches d'atmosphère** listées dans la rubrique en juin 2023 mais non captées à cette date : captures de février 2024 (`v6_2023-12_2024-05`) et de 2024 récupérées sur la Wayback Machine.
- **Fiches d'écologie n°1 à 5** : captures du 10 juin 2023 récupérées sur la Wayback Machine (`tools/captures/`, non versionné).
- **Activités en ligne** : la simulation Bokeh d'origine (`assets/simulations/temperature-planetes.html`) et la fiche PDF sur la loi de Stefan-Boltzmann.
- **Mentions légales** : réécrites (la page d'origine contenait des coordonnées personnelles).

Les liens vers Enviro'SYA et Géosons renvoient vers les deux autres sites reconstitués.

## Images

Très peu d'images du site ont été archivées. Celles qui existent viennent de la sauvegarde navigateur de juin 2023 et du site Enviro'SYA (photos de classe, visages floutés). 26 schémas ont été repris des documents de cours (`~/Enseignement/2021-24 SYA/`), rapprochés par le texte qui les entoure puis vérifiés à l'œil : leur provenance est dans `tools/cours/SOURCES.tsv`. Les autres restent référencées dans le Markdown et sont masquées tant que le fichier manque : la liste est dans `tools/images-manquantes.tsv` (colonne `chemin_dans_le_site`). Pour en remettre une, il suffit de déposer le fichier à ce chemin.

Toute photo de personnes doit être floutée avant publication (`tools/blur.py` et `tools/faces.swift`, comme pour Enviro'SYA).

## Structure

| Dossier / fichier | Contenu |
|---|---|
| `_posts/` | 40 fiches de cours (catégorie `carnets`, champ `domaines`) et 15 billets du blog Enviro'SYA (catégorie `blog`) |
| `carnets-de-sciences/` | les six rubriques (texte d'introduction + liste des fiches) |
| `envirosya.md`, `activites-en-ligne.md`, `mediation-scientifique.md`, `blog.html` | rubriques du menu |
| `_layouts/domaine.html` | page de rubrique : fiches dont `domaines` contient la rubrique |
| `tools/build_tk.py` | conversion des captures en Markdown (régénère `_posts/` et `carnets-de-sciences/`) |

## Aperçu local

```bash
JEKYLL_NO_BUNDLER_REQUIRE=true jekyll serve --source site_terraklima --port 4012
```

Puis ouvrir http://localhost:4012/terraklima/.

## Publication

Le workflow `.github/workflows/pages.yml` construit et publie le site sur GitHub Pages à chaque envoi sur `main`, comme pour Géosons et Enviro'SYA.

> **Décembre 2026 :** les cours et fiches thématiques (anciens « Carnets de sciences », 40 fiches et 6 rubriques) ont été déplacés vers le site Enviro'SYA (`/envirosya/fiches-de-cours/`). Les anciennes adresses redirigent vers la nouvelle (dossier `redirections/`). Ne pas relancer la partie « carnets » de `tools/build_tk.py`, qui les recréerait ici.
