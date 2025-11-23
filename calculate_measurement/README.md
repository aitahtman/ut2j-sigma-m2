# calculate_measurement : calcul de chiffres clés

## Description

Chaîne de traitement (ETL) pour calculer des chiffres clés par entité territoriale
(ex. commune) à partir de différentes couches géographiques. Les couches sont
intersectées avec les limites territoriales puis un indicateur est calculé en
fonction du type de géométrie :
- Polygon → surface
- LineString → longueur
- Point/Autres → comptage

Le résultat final est la couche territoire enrichie avec une colonne par
« descripteur » (clé) puis exportée en GeoPackage (`resultat.gpkg`).

## Prérequis
- Python 3.10+
- geopandas, pandas, fiona, shapely, pyproj (voir `environment.yml`)
- Données en entrée supportées par GDAL/OGR (ex. Shapefile, GeoPackage)

## Installation rapide (conda)
```
conda env create -f environment.yml
conda activate ut2j-sigma-m2
```

## Configuration
Fichier JSON décrivant les entrées/sorties. Schéma simplifié :
```
{
  "output_folder": "/chemin/vers/sortie",
  "territory": {
    "key": "communes",
    "id_field": "INSEE_COM",
    "read_options": { "filename": "/chemin/territoire.shp" }
  },
  "descriptors": [
    {
      "key": "surf_boisee",
      "read_options": { "filename": "/chemin/bois.shp" }
    },
    {
      "key": "len_cours_eau",
      "read_options": { "filename": "/chemin/cours_eau.shp" }
    },
    {
      "key": "nb_stations",
      "read_options": { "filename": "/chemin/stations.shp" }
    }
  ]
}
```

Notes configuration
- `read_options` est passé tel quel à `geopandas.read_file(**read_options)`.
- Le système reprojette automatiquement les descripteurs vers le CRS du
  territoire si nécessaire.
- `id_field` est l'attribut utilisé pour agréger les résultats par entité.
- `output_folder` doit exister et être accessible en écriture.

## Exécution
Depuis le dossier `calculate_measurement/src` :
```
python calculate_measurement.py
```
Par défaut, le script utilise `../configuration/config.json`. Vous pouvez aussi
utiliser la fonction `run` dans votre propre code :
```
from calculate_measurement import run
run("../configuration/config.json")
```

## Sorties
- GeoPackage: `<output_folder>/resultat.gpkg` contenant la couche territoire et,
  pour chaque descripteur, une colonne avec la mesure agrégée.

## Journalisation
- Un fichier de log est écrit dans `_DATA/logs/calculate-measurement.log` quand
  le module est exécuté en tant que script. La console affiche également les
  messages.

## Remarques CRS et unités
- Les unités de surface/longueur dépendent du CRS du territoire. Utiliser un CRS
  projeté métrique (ex. EPSG:2154) pour obtenir des mètres/m².

