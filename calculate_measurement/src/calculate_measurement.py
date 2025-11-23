"""
# TODO :
- Chargement de la configuration (json)
- Lecture des données d'entrée
  - Limites territoriales
  - Couches de superposition
- Découpage des couches de superposition par les limites territoriales (ex. communes)
- Calcul de nos indicateurs
- Export des résultats

"""
import os
import logging
import geopandas as gp
import project_constants as pc


def run():
    print("Start calculate measurement...")

    # Extraction (E)

    # Transformation (T)

    # Chargement (L)

    print("End calculate measurement...")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(os.path.join(
                pc.LOGS_FOLDER, "calculate-measurement.log"), mode="w"),
            logging.StreamHandler()
        ]
    )
    run()
