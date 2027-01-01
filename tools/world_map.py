#!/usr/bin/env python3
"""PokeProf - whole-world map picture, and since v0.58 the game's land (tools/map_build.py runs it).

    python3 tools/world_map.py OUT.png              the world plan with names
    python3 tools/world_map.py OUT.png --no-names   the land only
    python3 tools/world_map.py OUT.json --game=COL,ROW,WIDTH,HEIGHT
        that rectangle of the land in mapart.js's format: {bounds, terrain, outline}. Roads, towns and places
        are not included (tools/map_build.py makes those). The game's map is 57.5,83,72.5,50.5 (v0.58).

Needs: pip install numpy opencv-python-headless shapely cairocffi (and the DejaVu Sans font for the names);
--game also needs scikit-image. Same inputs give the same result. It only writes the OUT file you name, and
refuses mapart.js: tools/map_build.py writes that.

What it does (DESIGN.md: Map System -> World Map Look -> World Plan):
  1. LAYOUT, below: every region's rough outline, mountain ranges, climate, lakes, towns and names, in map
     squares (the same units as mapCol/mapRow). Change these to move or reshape a region.
  2. Kanto, Johto and Sevii come from tools/map_build.py and the repo's own data, so their places, roads
     and coasts near places stay exactly where the live map has them.
  3. HOENN, below: the draft dots, links and land shapes (in the game since v0.58; locations.js has the live dots).
  4. Outlines are roughened into coasts, ranges into mountains; rivers run downhill to the sea; snow, desert
     and woods follow the climate list. Close to a place or road the land is held still.
It prints any place on the wrong side of the coast and any ship lane that crosses land.
"""
import sys, os, re, json, math, heapq, random, io, contextlib
import numpy as np, cv2
import cairocffi as cairo
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely.affinity import translate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
if len(ARGS) != 1 or os.path.basename(ARGS[0]) == 'mapart.js': sys.exit('usage: python3 tools/world_map.py OUT.png [--no-names]  or  OUT.json --game=COL,ROW,WIDTH,HEIGHT')
GAME = next(([float(v) for v in a[7:].split(',')] for a in sys.argv if a.startswith('--game=')), None)
if GAME and len(GAME) != 4: sys.exit('--game needs four numbers: COL,ROW,WIDTH,HEIGHT')
NAMES = '--no-names' not in sys.argv

# ------------------------------------------------------------------ LAYOUT (map squares)
# Kalos, Paldea, Unova and Orre: one western continent
WEST = [(40.0,66.0),(42.3,64.3),(44.0,65.2),(46.0,64.2),(48.0,63.6),(48.6,61.0),(47.8,58.8),(49.6,57.4),(51.0,59.4),(52.4,61.6),(54.6,60.8),(56.0,58.6),(58.6,57.0),(61.0,55.2),(63.2,56.8),(65.6,55.0),(68.0,55.8),(70.0,58.2),(69.0,61.0),(70.6,63.4),(69.0,66.4),(70.0,69.2),(68.0,72.2),(67.6,75.6),(66.0,79.0),
 (65.6,82.4),(67.0,85.6),(65.0,88.6),(65.0,91.8),(62.6,94.0),(63.2,97.0),(60.6,99.0),(60.6,101.6),(58.2,103.0),(56.8,104.6),(58.6,106.6),(57.6,109.0),(59.0,111.4),(57.4,113.8),(58.4,116.6),(56.2,119.4),(53.6,119.8),(52.8,116.4),(51.5,112.6),(50.4,117.0),(49.6,120.6),(46.8,122.2),(44.2,120.4),(43.6,116.6),(42.3,112.2),
 (41.0,116.6),(40.2,120.0),(37.2,121.0),(34.0,120.2),(31.6,121.2),(29.6,120.0),(28.4,122.8),(25.6,123.2),(23.8,126.0),(20.4,125.0),(18.6,127.4),(16.0,126.0),(16.8,122.8),(14.0,121.4),(12.4,118.4),(9.4,117.4),(7.2,119.4),(4.6,118.4),(3.0,115.4),(5.0,113.0),(2.4,110.8),(4.2,108.0),(7.6,107.8),(9.2,105.6),(12.2,106.6),(15.2,107.8),(18.0,106.6),(20.6,107.8),(24.0,105.6),(27.0,107.6),(30.0,108.8),(32.6,107.4),
 (33.8,104.6),(32.6,101.8),(34.2,99.4),(36.6,98.2),(37.2,96.2),(40.0,95.0),(42.4,95.4),(44.4,93.0),(43.0,90.4),(40.4,91.4),(38.2,89.0),(35.6,88.6),(33.6,90.4),
 (31.8,92.6),(33.4,95.2),(31.0,97.0),(30.4,99.6),(27.2,100.2),(25.0,102.4),(21.8,101.8),(19.4,103.8),(17.0,102.4),(14.6,103.0),(12.2,101.0),(10.8,98.2),(8.0,97.2),(7.4,94.0),(9.0,91.6),(6.8,89.0),(8.6,85.6),(7.8,82.4),(10.4,80.4),(13.4,81.0),(15.4,78.8),(18.6,79.6),(21.8,78.6),(25.0,79.8),(28.2,79.2),(31.0,81.4),(33.4,80.8),
 (35.4,78.8),(38.6,79.8),(41.4,78.0),(44.2,78.6),(46.8,76.6),(46.2,74.0),(44.2,72.6),(45.6,70.4),(43.0,69.6),(41.6,68.0)]
# Galar, with the Crown Tundra on its south end
GALAR = [(1.0,40.6),(3.6,39.2),(6.2,40.2),(8.4,38.8),(10.6,39.8),(12.8,38.2),(15.4,37.2),(17.2,35.6),(16.6,38.2),(14.2,40.4),(12.0,42.0),(11.0,43.8),(13.2,44.0),(15.2,43.0),(16.2,45.0),(14.0,46.8),(14.8,48.8),(16.0,50.4),(13.4,51.2),(11.6,52.4),(12.6,54.4),(11.0,56.4),(12.6,58.4),(11.0,60.6),(13.0,62.4),(11.2,64.4),
 (13.6,65.2),(12.2,67.2),(14.8,68.2),(12.8,70.0),(15.2,71.4),(13.4,73.4),(12.0,75.4),(8.8,75.6),(6.4,75.0),(7.0,72.6),(5.4,71.0),(3.0,71.0),(1.0,69.2),(2.4,66.8),(5.0,65.2),(4.4,63.4),(2.4,62.6),(3.4,60.2),(1.6,57.8),(2.6,55.6),(1.0,53.4),(2.4,52.0),(-.2,50.6),(-1.0,48.0),(.6,45.8),(3.4,44.6),(1.2,43.0)]
# Isle of Armor
ARMOR = [(18.0,54.0),(19.6,53.0),(21.4,53.4),(22.6,55.0),(21.6,56.6),(22.2,58.2),(20.2,58.6),(19.4,57.2),(17.8,57.4),(17.0,55.8)]
# Sinnoh, with Fiore (south-west) and Almia (south-east) as plain land
SINNOH = [(112.0,37.0),(114.6,35.8),(117.0,37.2),(116.4,39.4),(118.2,41.0),(120.6,40.8),(122.0,42.6),(124.6,42.4),(126.0,44.2),(125.4,46.0),(128.0,46.4),(130.2,48.0),(131.6,49.6),(129.4,51.0),(127.4,50.8),(127.4,52.6),(129.0,53.8),(131.0,53.0),(133.8,52.2),(136.4,53.4),(134.8,55.4),(132.0,56.0),(130.6,58.2),(131.8,60.2),(129.0,61.0),(128.0,63.6),(125.4,63.0),(124.6,65.6),(121.4,66.4),(119.8,63.8),(117.2,63.4),(117.0,60.4),(114.2,59.6),(112.6,56.8),(110.0,57.8),(107.6,56.0),(105.8,57.4),
 (103.8,56.2),(102.2,57.8),(103.0,60.2),(100.6,61.6),(99.4,64.0),(96.4,63.4),(96.0,60.8),(93.0,61.0),(91.8,58.2),(88.8,57.4),(89.8,54.8),(92.0,53.4),(91.0,51.2),(94.0,50.4),(96.0,52.0),(98.2,49.8),(100.4,50.4),(101.4,48.2),(100.4,46.0),(102.8,44.8),(101.8,42.6),(104.4,41.4),(107.0,42.2),(108.0,40.0),(110.6,39.8),(110.6,37.8)]
# Sinnoh: the Battle Zone island
BATTLE = [(122.0,36.4),(124.2,34.6),(127.2,35.4),(129.8,34.8),(132.0,37.0),(131.0,39.4),(128.8,40.4),(126.8,38.8),(124.6,40.0),(122.8,38.8)]
# the land north of Johto and Kanto: Kitakami
CAP = [(84,91.4),(80.6,91.3),(77.6,91.2),(75.8,90.6),(74.6,89.4),(75.4,87.8),(73.0,86.0),(74.0,83.6),(76.8,83.2),(78.2,81.2),(81.2,81.6),(83.0,79.6),(85.6,79.8),(86.6,77.6),(89.0,76.8),(89.0,74.4),(91.2,73.0),(90.4,70.6),(93.0,69.4),(95.4,70.4),(97.0,68.0),(100.2,67.2),(102.6,68.8),(105.0,67.4),(107.6,68.4),(108.4,70.8),(111.0,70.4),(113.0,72.2),(115.8,71.2),(118.8,72.8),(119.4,75.2),(122.2,75.4),(124.6,77.4),(123.0,79.6),(125.2,81.8),(123.4,83.8),(124.0,86.0),(122.4,87.8),(121.5,90),(121,92),(100,95),(90,94),(87,92.6)]
# Hoenn mainland, added around the draft shapes below (Hoenn squares: 0,0 is HOENN_AT)
HOENN = [(-.8,-1.4),(1.6,-2.6),(4.4,-1.9),(6.8,-3.0),(9.6,-2.3),(12.2,-3.2),(14.6,-2.0),(17.6,-2.6),(20.4,-1.7),(23.0,-2.0),(23.4,.2),(22.2,2.4),(21.6,5.8),(22.9,7.6),(20.6,8.8),(17.4,8.5),(14.6,8.5),(14.0,7.3),(13.4,7.1),(12.9,9.0),(13.0,11.4),(12.3,14.4),(11.4,16.4),(9.4,15.4),(7.6,16.4),(5.4,15.7),(3.4,14.5),(1.0,13.8),(-.4,12.4),(.3,10.2),(-1.0,8.2),(.1,6.0),(-1.3,3.6),(-.4,1.2)]
# Alola: Melemele, Akala, Ula'ula, Poni
MELE = [(136.0,82.6),(138.2,80.6),(141.0,81.0),(143.2,82.8),(145.0,84.6),(143.4,86.8),(140.6,87.6),(138.0,86.6),(137.2,84.6)]
AKALA=[(149.4,79.6),(152.4,78.8),(155.6,79.8),(157.4,82.0),(156.2,84.6),(157.2,86.6),(154.4,87.8),(151.8,86.4),(149.8,87.4),(148.0,85.0),(149.4,82.4)]
ULA=[(153.4,92.6),(156.0,90.8),(159.4,91.4),(162.0,93.8),(161.6,97.0),(162.6,99.6),(159.8,102.2),(156.6,101.4),(154.0,102.6),(151.4,100.2),(152.2,97.4),(151.0,95.0)]
PONI=[(138.4,93.8),(141.2,92.2),(144.6,93.0),(146.4,95.6),(145.2,98.4),(146.0,100.4),(142.8,101.4),(140.2,100.0),(137.6,100.6),(136.4,97.6),(137.8,95.8)]
# Faraway Island (scenery only)
FARA = [(99.8,130.8),(101.2,129.4),(103.2,130.0),(103.8,131.6),(102.6,133.0),(100.6,132.8)]
# small islands (x, y, radius)
ISLES = [(98.4,44.4,.8),(105.6,38.8,.6),(103.2,39.6,.45),(134.6,40.8,.6),(137.2,39.2,.45),(139.6,37.4,.55),(142.2,35.4,.35),(134.2,45.2,.45),
 (84.2,75.4,1.0),(82.4,77.0,.4),(127.2,68.4,.45),(125.6,70.6,.5),(123.4,72.4,.4),(138.6,55.4,.4),
 (70.6,96.8,.6),(69.2,99.4,.4),(71.8,91.6,.4),(67.6,102.4,.5),(66.0,104.6,.3),(71.4,78.8,.4),(73.2,70.2,.35),
 (1.8,77.6,.5),(3.6,78.4,.35),(17.4,66.8,.6),(17.8,69.4,.5),(17.0,72.4,.35),(12.8,77.4,.4),(-2.6,55.4,.35),
 (3.6,92.4,.55),(4.0,96.4,.4),(35.8,93.0,.5),(36.2,103.4,.5),(28.2,103.6,.35),(38.4,61.8,.4),(37.0,64.4,.3),
 (54.4,123.4,.5),(46.0,124.8,.35),(1.0,122.0,.5),(11.4,122.6,.45),(27.6,126.8,.45),
 (133.4,80.4,.5),(130.8,78.6,.35),(146.8,88.8,.4),(148.6,90.0,.3),(164.0,103.4,.3),(134.4,90.4,.3),
 (104.6,130.2,.22)]
# mountain ranges: points along the crest (x, y, half-width, height)
RANGES = [
 [(66.6,56.6,2.4,1.0),(67.0,60.4,3.4,1.35),(65.6,64.6,3.4,1.35),(66.0,69.0,2.7,1.15),(64.4,73.6,2.3,1.0),(63.2,78.0,2.4,1.0),(60.2,81.8,2.5,1.0),(55.6,83.4,2.1,.9),(50.4,82.6,2.0,.9),(45.4,83.6,2.0,.9),(40.0,83.0,1.9,.9),(35.0,84.6,2.0,.9),(30.4,83.0,2.0,.9),(25.4,84.0,2.5,1.15),(20.4,82.6,2.8,1.3),(16.0,83.6,1.9,.95),(13.0,82.8,1.1,.6)],
 [(62.4,80.0,1.8,.9),(62.6,84.6,1.8,.8),(60.8,89.6,1.7,.8),(59.4,94.6,1.7,.8),(56.8,98.4,1.6,.85),(54.6,101.4,1.7,1.0),(50.6,100.0,1.2,.7)],
 [(45.6,98.2,1.2,.65),(41.6,99.2,1.6,.9),(38.4,101.0,2.0,1.1),(37.0,104.8,1.9,1.05),(36.4,108.6,1.6,.9),(33.4,111.8,1.5,.8),(29.4,112.0,1.9,.9),(26.2,114.4,2.2,1.0),(24.6,118.0,1.8,.85),(25.4,121.2,1.0,.5)],
 [(6.4,110.2,1.2,.7),(8.8,112.4,1.4,.85),(9.6,115.2,1.0,.55)],
 [(12.0,97.0,1.2,.7),(14.6,99.2,1.3,.75),(17.4,100.2,.8,.4)],[(25.0,95.0,1.0,.6),(28.6,93.6,1.2,.7)],[(10.6,90.0,.9,.5),(12.6,92.6,.9,.45)],[(27.8,88.6,1.0,.55),(24.6,88.0,.8,.35)],
 [(43.4,67.4,.9,.5),(46.4,68.8,1.3,.75),(48.6,72.0,1.3,.75),(50.4,75.0,.9,.45)],[(58.2,60.2,1.0,.5),(61.4,60.0,1.2,.6),(64.6,60.2,1.6,.8)],[(56.6,77.4,1.0,.5),(59.6,79.0,1.3,.6)],
 [(56.0,108.8,.9,.5),(55.0,112.4,.9,.45)],
 # Galar
 [(8.4,42.6,1.3,.7),(7.0,46.4,1.7,.95),(7.6,50.6,1.6,.9),(6.4,54.4,1.1,.55),(7.4,59.6,1.2,.6),(8.4,63.4,1.5,.75),(8.0,67.2,2.3,1.1),(9.6,70.4,2.7,1.25),(9.6,73.4,1.7,.85)],[(13.8,45.0,1.0,.55),(12.6,48.0,1.5,.8),(13.0,50.4,1.0,.5)],[(4.6,69.0,1.3,.65),(7.0,69.4,1.7,.8)],
 [(20.0,54.8,.9,.7),(20.6,57.0,.7,.45)],
 # Sinnoh, Fiore, Almia
 [(114.0,37.2,1.1,.7),(113.8,40.6,1.7,1.1),(114.6,44.4,1.8,1.25),(113.6,48.2,1.7,1.2),(114.2,52.0,1.5,1.05),(113.2,55.6,1.2,.8),(116.2,58.4,1.3,.75),(119.6,60.4,1.8,1.0),(123.2,62.4,1.5,.8),(127.2,60.6,1.1,.5)],
 [(114.8,46.0,1.2,.7),(118.2,44.6,1.2,.65),(121.6,45.2,1.5,.8),(124.2,47.6,1.2,.6)],[(112.6,46.6,1.0,.6),(108.8,45.0,1.1,.6),(105.6,46.0,1.1,.55)],[(107.0,53.4,.9,.4),(103.8,52.8,1.1,.55),(99.6,54.0,1.3,.7),(95.8,55.6,1.5,.8),(92.4,56.6,1.1,.55)],[(98.4,58.0,.8,.4),(99.0,61.4,.9,.45)],
 [(125.2,37.0,1.0,.6),(128.0,37.4,1.5,1.1),(130.4,37.6,1.0,.55)],[(131.6,54.4,.9,.45),(134.6,53.8,1.0,.55)],
 # Kitakami - Kanto - Johto
 [(94.0,72.4,1.6,.8),(96.6,73.4,2.5,1.3),(100.0,71.2,1.4,.7),(104.0,71.4,1.4,.7),(107.6,74.0,1.9,1.0),(110.0,77.8,2.2,1.1),(111.2,81.6,2.4,1.15),(110.6,85.4,2.7,1.2),(108.4,88.4,2.4,1.25)],
 [(111.4,80.4,1.8,.9),(114.4,77.8,1.6,.8),(117.4,77.2,1.3,.6)],[(112.0,85.8,2.0,.95),(115.6,86.6,1.8,.85),(118.4,87.0,1.4,.7)],[(121.0,78.4,1.0,.55),(121.6,81.6,1.1,.55)],
 [(108.0,86.4,2.0,1.0),(104.8,83.8,1.9,.9),(101.2,82.4,1.4,.65),(97.4,83.2,1.9,.9),(93.2,84.0,2.2,1.0),(88.8,84.6,2.3,1.05),(84.4,86.0,2.2,1.0),(80.6,87.6,1.9,.9),(77.6,87.2,1.4,.65)],
 [(93.4,83.4,1.6,.8),(92.8,79.8,1.4,.7),(94.6,76.4,1.6,.8),(96.4,74.4,1.6,.9)],[(88.4,84.0,1.4,.7),(86.4,81.4,1.1,.5)],[(82.0,87.8,1.4,.7),(81.6,90.8,1.1,.5)],
 # Alola
 [(139.4,83.0,1.3,.75),(142.0,84.6,1.4,.8)],[(152.8,81.8,1.6,1.0),(154.8,84.8,1.1,.6)],[(156.8,95.8,2.9,1.45),(158.8,98.8,1.3,.6)],[(140.0,96.0,1.3,.75),(143.2,96.4,1.6,.9),(142.4,99.0,1.2,.6)],
]
# Hoenn's north and west ranges, in Hoenn squares
HRANGES = [[(-.2,.8,1.1,.6),(1.6,-1.3,1.1,.65),(5.0,-1.0,1.0,.6),(8.6,-1.5,1.1,.65),(12.2,-1.9,1.2,.7),(15.8,-1.4,.9,.5),(19.6,-1.1,.8,.45),(22.2,-.9,.7,.35)],[(-.2,3.0,1.0,.6),(.2,5.4,.8,.45)]]
# climate (x, y, x-radius, y-radius, strength): snow, dry land, woods
COLD = [(114,37.4,7.5,6.0,1.35),(108.6,40.6,3.4,3.0,.8),(120.0,41.0,3.6,2.4,.7),(67.4,59.4,5.0,5.2,1.25),(66,64.6,3.0,3.4,.9),(66.6,70.4,2.4,2.4,.6),(21,81.6,6.2,3.2,1.15),(10.2,45.4,5.6,2.6,1.1),(13.8,44.6,2.6,2.2,.9),(8.6,71.2,7.6,5.6,1.7),(38.8,100.2,3.4,2.6,.95),(156.8,95.6,1.7,1.7,1.0),(129.0,35.2,3.6,2.0,.5),(46.6,98.0,2.2,1.4,.5)]
DRY=[(17.0,112.6,7.6,6.0,1.5),(24.0,111.0,5.0,4.0,.8),(14.4,117.2,4.6,3.6,1.0),(12.0,92.6,3.8,3.8,1.15),(46.8,109.2,2.1,2.6,1.35),(64.4,72.6,1.8,2.6,.6),(56.8,70.6,2.6,2.0,.9),(159.4,98.0,2.0,1.6,1.2),(28.4,96.6,3.0,2.4,.6),(20.2,56.4,.9,.9,.7),(6.6,56.6,1.6,1.3,.8),(152.4,82.8,1.1,1.0,.4),(127.6,54.0,2.2,1.6,.4)]
WET=[(107.2,47.8,2.6,1.8,1.1),(122.0,50.4,2.2,1.4,.6),(118.0,56.6,2.0,1.2,.7),(98.6,60.0,2.4,2.0,.8),(123.0,64.2,2.6,1.6,.9),(57.4,63.6,2.4,2.0,.9),(52.0,68.4,2.6,2.2,.9),(60.4,74.8,2.4,2.0,1.0),(50.6,91.0,4.4,3.4,1.0),(56.0,88.0,2.6,2.6,.8),(27.6,86.4,2.4,1.8,1.0),(14.8,87.4,2.0,1.4,.6),(23.6,98.8,2.2,1.6,.8),(55.8,106.8,1.8,2.4,1.0),(39.0,114.8,2.2,2.6,.9),(46.4,103.2,1.6,1.4,.6),(5.0,60.8,2.6,2.2,.9),(3.0,48.6,2.4,2.2,.6),(9.6,57.6,1.8,1.6,.6),
 (31.6,116.0,2.6,2.6,.8),(20.6,122.8,2.6,2.0,.9),(6.0,116.4,2.0,1.6,.7),(100.8,76.2,3.0,2.2,.9),(104.6,78.0,2.6,2.2,1.0),(101.0,85.2,1.7,2.0,1.4),(116.6,81.6,3.2,2.4,.9),(119.6,84.4,2.0,1.8,.8),(90.2,80.0,2.4,1.8,.9),(83.6,83.0,2.4,1.4,.8),(79.4,84.6,1.8,1.4,.6),(154.0,86.0,2.4,1.4,1.1),(142.0,86.0,2.0,1.2,.7),(153.6,99.2,1.8,2.0,.9),(139.6,98.6,1.8,1.4,.8),(18.6,55.8,1.2,1.2,1.0),(101.8,131.0,1.2,1.2,1.4)]
# lakes (x, y, x-radius, y-radius)
LAKES = [(105.0,54.2,.9,.8),(122.8,53.0,1.0,.8),(110.4,41.4,.8,.6),(96.4,73.2,.75,.55),(105.0,75.6,.7,.5),(12.6,86.0,1.8,1.4),(5.6,57.4,1.0,1.4),(8.8,71.4,.7,.5),(43.2,72.6,.5,.4),(52.6,72.0,.6,.4),(48.2,87.6,1.1,.7),(58.0,93.4,.5,.6),(49.4,96.0,.7,.5),(47.0,103.4,.6,.5),(95.0,58.4,.6,.5),(121.4,58.0,.6,.4),(92.8,74.9,.4,.3),(116.6,74.6,.7,.5),(86.2,82.6,.5,.35),(157.2,99.6,.5,.35),(141.4,98.0,.4,.3),(29.6,117.0,.6,.45)]
# Unova's two big rivers
CANALS = [[(47.6,97.0),(45.2,100.2),(43.4,103.2),(43.6,106.4),(42.8,109.6),(42.4,113.6)],[(57.4,95.6),(52.8,98.6),(50.8,102.0),(51.4,105.6),(50.8,109.0),(51.6,113.8)]]
# water kept open (from, to, half-width): Johto - Unova channel, Hoenn - Johto strait, Kitakami - Almia, Cianwood's strait
CHANNELS = [((71.5,72),(70.5,90),1.7),((70.5,90),(66.5,101),1.7),((66.5,101),(60.8,108),1.2),((60.8,108),(60.2,124),1.0),((66.5,102.4),(90,103.6),.75),((101,65.2),(118,68.6),1.0),
 ((73.5,92.3),(83.0,92.05),.38),((83.0,92.05),(85.6,94.4),.38),((85.6,94.4),(87.2,97.6),.42)]
# hand fixes to the finished coast, sea first (Dec 29, 2026 review)
SEA_FIXES = [[(75.25,116.0),(76.4,116.0),(78.9,116.5),(79.0,119.2),(76.6,119.2),(75.7,118.3),(75.2,117.1)], [(80.8,116.4),(83.4,116.4),(83.4,119.0),(80.8,119.0)],  # clears the stray shapes east of Route 110
 [(122.95,87.1),(125.3,87.1),(125.3,88.72),(122.95,88.72)], [(123.9,99.5),(125.9,99.5),(125.9,101.1),(123.9,101.1)], [(123.9,102.2),(126.3,102.2),(126.3,104.9),(123.9,104.9)]]  # unnamed islands east of Kanto
LAND_FIXES = [[(78.4,117.5),(79.5,117.6),(80.5,118.1),(81.4,119.0),(81.6,119.7),(80.9,120.05),(79.8,119.95),(79.1,119.4),(78.7,118.5)],  # the island off Slateport, shaped like the official Hoenn map's
 [(99.9,87.0),(101,86.6),(102.1,87.0),(102.2,88.1),(101.6,88.75),(100.4,88.75),(99.8,88.1)]]  # solid ground under the Lake of Rage; the lake is drawn on top
RAGE_LAKE = [(100.15,87.1),(100.5,86.65),(101.1,86.45),(101.75,86.65),(102.0,87.2),(101.85,87.85),(101.45,88.3),(100.95,88.4),(100.45,88.2),(100.15,87.7)]
CERULEAN_RIVER = [(118.5,89.55),(119.3,89.45),(120.0,89.5),(120.8,89.58),(121.6,89.4),(122.2,89.0),(122.8,88.5)]
POWER_PLANT_RIVER = [(123.5,91.0),(123.44,90.4),(123.55,89.8),(123.45,89.2),(123.55,88.3)]
CRATER = (18.8,90.4)  # Paldea's Great Crater
VOLCANOES = [(128.0,37.2,2.6),(152.8,81.4,2.4),(121.0,61.0,2.4)]  # Stark Mountain, Wela Volcano, Almia's
# town markers in regions not built yet (x, y, size) - approximate
CITY = [ # Galar
 (7.4,40.6,1.5),(7.0,48.0,1.2),(2.8,50.4,.8),(3.2,54.0,.8),(5.0,55.4,1.0),(9.4,53.0,.8),(12.6,45.6,.8),(12.6,49.2,.7),(9.6,59.0,.8),(6.2,62.2,.5),
 # Kalos
 (55.4,65.6,1.9),(44.6,66.8,.8),(47.0,67.0,.6),(46.8,71.2,.7),(53.0,63.4,.7),(55.0,72.0,.7),(62.4,64.6,.7),(61.8,71.4,.7),(60.6,76.8,.7),
 # Paldea
 (18.8,96.6,1.3),(10.6,94.6,.8),(29.6,91.4,1.0),(14.0,95.2,.6),(28.0,96.8,.6),(22.8,84.6,.6),(9.0,89.4,.7),(25.2,91.0,.6),(18.6,101.0,.5),
 # Unova
 (47.4,119.6,1.5),(47.2,105.6,1.1),(40.0,108.6,.9),(39.4,103.4,.7),(46.8,100.6,.9),(37.6,117.4,.9),(56.4,116.6,.7),(55.6,109.4,.8),(54.0,104.6,.7),
 # Sinnoh
 (106.6,50.4,1.1),(109.8,51.2,.8),(107.8,44.0,.8),(101.6,47.0,.8),(118.2,50.8,1.0),(123.6,46.4,.9),(130.0,49.6,.9),(120.4,55.6,.8),(115.4,38.6,.7),(126.2,36.2,.6),(105.6,55.2,.6),
 # Kitakami
 (102.4,73.8,.8),
 # Alola
 (141.0,83.0,1.1),(150.4,85.4,.9),(154.8,82.6,.6),(159.2,93.0,.9),(153.6,97.2,.6),(141.8,94.0,.6)]
# names (text, x, y, size, colour, italic = scenery only, align)
BUILT, NEXT, LATER, SCENE = '#b8f28a', '#ffd257', '#ffffff', '#d5e0e6'  # built, next, later, scenery only
LAB = [('GALAR',18.6,47.6,3.6,LATER,False,'l'),('Isle of Armor',20,61.4,2.2,LATER),('Crown Tundra',18.6,72.0,2.4,LATER,False,'l'),('KALOS',39.4,58.6,3.8,LATER),('PALDEA',29.4,77.0,3.6,LATER),
 ('UNOVA',42.0,126.4,3.8,LATER),('Blueberry Academy',56.4,128.9,2.1,LATER),('SINNOH',142.8,49.6,3.8,LATER),('Kitakami',82.6,71.0,2.6,LATER),
 ('JOHTO',86.6,90.6,3.0,BUILT),('KANTO',116.8,84.6,3.0,BUILT),('SEVII',128.6,116.4,3.0,BUILT,False,'l'),('HOENN',84.0,120.6,3.1,NEXT),('ALOLA',149.0,107.6,3.8,LATER),
 ('Orre',8.0,125.0,2.8,SCENE,True),('Fiore',84.2,58.0,2.6,SCENE,True),('Almia',139.6,61.0,2.6,SCENE,True),('Faraway Island',99.6,136.2,2.1,SCENE,True),
 ('Winds & Waves',22,134.4,2.8,SCENE),('2027 games, open sea for now',22,137.2,1.55,SCENE)]

# ------------------------------------------------------------------ HOENN (draft, Dec 2026: DESIGN.md "Hoenn Region" -> Map Draft)
HOENN_AT = (62, 107)  # where Hoenn's square 0,0 sits on the world map
HPOS = {'route115':(1.5,5.5),'meteorFalls1F':(1.5,3.5),'route114':(3,2),'desertUnderpass':(2,1),'fallarborTown':(4.5,.5),'route113':(7.5,.5),'route111N':(11,.5),
'route111Desert':(11,3),'mirageTower':(12,2),'desertRuins':(12,4),'route111S':(11,5.5),'mauvilleCity':(11,7.5),'route112N':(9.5,2),'fieryPath':(9.5,3),'route112S':(9.5,4),
'hoennAlteringCave':(10,10),'trainerHill':(12,6.5),'mtChimney':(7.5,2),'jaggedPass':(7.5,4),'magmaHideout':(6.5,3),'lavaridgeTown':(8,5.5),'rustboroCity':(1.5,7.5),'route116':(3.5,7.5),'rusturfTunnel':(5,7.5),'verdanturfTown':(6.5,7.5),
'route117':(8.5,7.5),'pokemonDaycareHoenn':(8.5,6.5),'route104N':(1.5,9.5),'petalburgWoods':(1.5,11),'route104S':(1.5,12.5),'petalburgCity':(3,12.5),'route102':(5,12.5),'oldaleTown':(6.5,12.5),
'route101':(6.5,13.5),'littlerootTown':(6.5,14.5),'route103':(8,11),'route110':(11,11),'newMauvilleEntrance':(12,10),'slateportCity':(11,14),'route109':(11,16.5),'route108':(9.5,18),'abandonedShip':(9.5,17),
'route107':(6.5,18),'dewfordTown':(4,18),'route106':(3,17),'graniteCave1F':(2,18),'route105':(1.5,15.5),'islandCave':(.5,14.5),
'route118':(15.5,7.5),'route119':(15.5,3.5),'fortreeCity':(18.5,.5),'route120':(20,2),'ancientTomb':(19,3),'scorchedSlab':(21,1),'route121':(23,5),
'hoennSafariGate':(23.5,4.5),'hoennSafariArea1':(24.5,3.5),'hoennSafariArea2':(23.5,3.5),'hoennSafariArea3':(23.5,2.5),'hoennSafariArea4':(24.5,2.5),'hoennSafariArea5':(25.5,3.5),'hoennSafariArea6':(25.5,2.5),
'route122':(23,6),'mtPyre1F':(24,6),'route123':(21.5,7.5),'lilycoveCity':(26,5),'aquaHideout':(27,4),'route124':(29,5),'route125':(31,3),'shoalCave':(31,2),'mossdeepCity':(33,5),
'route126':(29,8),'sootopolisCity':(29,9.5),'caveOfOriginEntrance':(30,9.5),'route127':(33,8),'route128':(33,12),'seafloorCavernEntrance':(31.5,12),'everGrandeCity':(35.5,12),'hoennVictoryRoad1F':(35.5,10.5),'hoennPokemonLeague':(35.5,9),
'route129':(33,14),'route130':(30,14),'mirageIsland':(30,15),'route131':(27.5,14),'skyPillar1F':(27.5,13),'pacifidlogTown':(25,14),'route132':(22,14),'route133':(18.5,14),'route134':(14.5,14),'sealedChamber':(14.5,15),
'sSTidal':(12,15),'battleResort':(26,17),'artisanCave':(27,17),'pokemonDaycareBattleResort':(26,16)}
HLINKS = [('littlerootTown', 'route101'), ('route101', 'oldaleTown'), ('oldaleTown', 'route102'), ('oldaleTown', 'route103'), ('route102', 'petalburgCity'),
 ('route103', 'route110'), ('petalburgCity', 'route104S'), ('route104S', 'petalburgWoods'), ('petalburgWoods', 'route104N'), ('route104N', 'rustboroCity'),
 ('route104S', 'route105'), ('route105', 'route106'), ('route105', 'islandCave'), ('route106', 'dewfordTown'), ('route106', 'graniteCave1F'), ('dewfordTown', 'route107'),
 ('route107', 'route108'), ('route108', 'abandonedShip'), ('route108', 'route109'), ('route109', 'slateportCity'), ('slateportCity', 'route110'),
 ('slateportCity', 'route134'), ('route110', 'mauvilleCity'), ('route110', 'newMauvilleEntrance'), ('mauvilleCity', 'route117'), ('route117', 'verdanturfTown'),
 ('route117', 'pokemonDaycareHoenn'), ('verdanturfTown', 'rusturfTunnel'), ('rusturfTunnel', 'route116'), ('route116', 'rustboroCity'), ('rustboroCity', 'route115'),
 ('route115', 'meteorFalls1F'), ('meteorFalls1F', 'route114'), ('mauvilleCity', 'route111S'), ('route111S', 'route112S'), ('route111S', 'route111Desert'),
 ('route111Desert', 'route111N'), ('route111Desert', 'desertRuins'), ('route111Desert', 'mirageTower'), ('route111N', 'route112N'), ('route111N', 'route113'),
 ('route112S', 'fieryPath'), ('fieryPath', 'route112N'), ('route112S', 'mtChimney'), ('mtChimney', 'jaggedPass'), ('jaggedPass', 'route112S'),
 ('jaggedPass', 'magmaHideout'), ('route110', 'hoennAlteringCave'), ('route111S', 'trainerHill'), ('route112S', 'lavaridgeTown'), ('route113', 'fallarborTown'), ('fallarborTown', 'route114'), ('route114', 'desertUnderpass'),
 ('mauvilleCity', 'route118'), ('route118', 'route119'), ('route118', 'route123'), ('route119', 'fortreeCity'), ('fortreeCity', 'route120'), ('route120', 'ancientTomb'),
 ('route120', 'scorchedSlab'), ('route120', 'route121'), ('route121', 'hoennSafariGate'), ('hoennSafariGate', 'hoennSafariArea1'), ('hoennSafariArea1', 'hoennSafariArea2'),
 ('hoennSafariArea2', 'hoennSafariArea3'), ('hoennSafariArea1', 'hoennSafariArea4'), ('hoennSafariArea1', 'hoennSafariArea5'), ('hoennSafariArea5', 'hoennSafariArea6'),
 ('route121', 'route122'), ('route122', 'route123'), ('route122', 'mtPyre1F'), ('route121', 'lilycoveCity'), ('lilycoveCity', 'aquaHideout'),
 ('lilycoveCity', 'route124'), ('route124', 'mossdeepCity'), ('route124', 'route125'), ('route124', 'route126'), ('mossdeepCity', 'route125'),
 ('mossdeepCity', 'route127'), ('route125', 'shoalCave'), ('route126', 'sootopolisCity'), ('sootopolisCity', 'caveOfOriginEntrance'), ('route126', 'route127'),
 ('route127', 'route128'), ('route128', 'seafloorCavernEntrance'), ('route128', 'everGrandeCity'), ('everGrandeCity', 'hoennVictoryRoad1F'),
 ('hoennVictoryRoad1F', 'hoennPokemonLeague'), ('route128', 'route129'), ('route129', 'route130'), ('route130', 'mirageIsland'), ('route130', 'route131'),
 ('route131', 'skyPillar1F'), ('route131', 'pacifidlogTown'), ('pacifidlogTown', 'route132'), ('route132', 'route133'), ('route133', 'route134'),
 ('route134', 'sealedChamber'), ('sSTidal', 'slateportCity'), ('battleResort', 'artisanCave'), ('battleResort', 'pokemonDaycareBattleResort')]
HSEA = ['abandonedShip', 'route105', 'route106', 'route107', 'route108', 'route122', 'route124', 'route125', 'route126', 'route127', 'route128', 'route129', 'route130', 'route131', 'route132', 'route133', 'route134', 'sSTidal', 'seafloorCavernEntrance', 'sealedChamber']
HHEALS = ['battleResort', 'dewfordTown', 'everGrandeCity', 'fallarborTown', 'fortreeCity', 'hoennPokemonLeague', 'hoennSafariGate', 'lavaridgeTown', 'lilycoveCity', 'littlerootTown', 'mauvilleCity', 'mossdeepCity', 'oldaleTown', 'pacifidlogTown', 'petalburgCity', 'pokemonDaycareBattleResort', 'pokemonDaycareHoenn', 'route111N', 'route119', 'rustboroCity', 'sSTidal', 'slateportCity', 'sootopolisCity', 'verdanturfTown']
HLANES = [[(12, 15), (12.5, 15.5), (12.5, 16.5), (23, 16.5), (23.5, 16), (23.5, 12), (26.25, 9.25), (26.25, 7.5), (27.5, 6.25), (28, 5.75), (28, -1.5)], [(23, 16.5), (25, 16.5)], [(27.5, 6.25), (26.9, 5.65)]]
def hoenn_shapes(shape, chaikin):
    P = lambda k: HPOS[k]
    MAINW=[(-.2,-1.1),(3,-1.5),(8,-1.3),(13,-1.5),(16,-1.3),(20,-1.5),(22.3,-.9),(22.5,1),(22.3,2.2),(24.2,1.9),(26.2,2.1),(26.6,3.2),(27.4,3.3),(27.55,4.4),(26.8,5.5),(25.9,5.9),(25.2,5.65),(24.4,5.35),
     (23.2,5.45),(22.2,5.6),(21.7,6.1),(21.9,6.7),(22.7,7.0),(23.4,7.2),(23.5,7.9),(22.6,8.3),(20,8.35),(17.5,8.25),(15.6,8.3),(14.4,8.2),(13.9,7.9),(13.2,8.3),(12.7,9.1),(12.75,10.4),(12.45,11.6),(12.2,12.6),(12.1,13.6),
     (11.75,14.7),(11.6,15.6),(11.4,16.6),(11.0,16.9),(10.5,16.5),(10.2,15.6),(9.6,15.2),(8.4,15.4),(7.2,15.55),(5.8,15.45),(4.6,15.0),(3.6,14.2),(2.8,13.6),(2.1,13.5),(1.4,13.7),(.9,13.2),(.75,12.0),(.6,10.8),(.75,9.6),(.6,8.4),(.45,7.0),(.6,5.6),(.35,4.2),(.1,2.4),(-.2,.8)]
    main=shape(MAINW,.07,3)
    bay103=shape([(9.0,10.5),(9.7,10.25),(10.2,10.6),(10.15,11.3),(10.3,12.0),(9.8,12.5),(9.1,12.35),(8.85,11.6)],.04,5,2)  # the water between Routes 103 and 110
    inlet118=shape([(13.0,8.6),(12.95,7.9),(13.15,7.2),(13.5,6.95),(13.85,7.3),(13.95,8.0),(14.0,8.6)],.03,7,2)
    main=main.difference(inlet118)
    def isl(cx,cy,r,s,sq=1.0): return shape([(cx+r*math.cos(t)*(1+.12*math.sin(3*t+s)),cy+sq*r*math.sin(t)*(1+.1*math.cos(2*t+s))) for t in [k*math.pi/6 for k in range(12)]],.03,s,2)
    dewford=shape([(1.3,17.6),(2.0,17.35),(2.7,17.65),(3.5,17.55),(4.5,17.5),(4.75,18.1),(4.4,18.6),(3.4,18.55),(2.5,18.7),(1.5,18.5)],.04,11,2)
    moss=shape([(31.9,4.5),(32.6,4.35),(33.6,4.3),(34.3,4.6),(34.4,5.3),(33.8,5.75),(32.8,5.7),(32.1,5.45)],.04,13,2)
    pyre=isl(24.08,6.12,.56,17,.85)
    crater=isl(29.5,9.5,1.45,19,.72); lagoon=Point(29.5,9.5).buffer(.36,24)
    grande=shape([(34.9,8.2),(35.8,8.1),(36.3,8.9),(36.35,10.4),(36.2,11.8),(36.0,12.5),(35.4,12.6),(35.0,12.1),(34.85,10.6),(34.7,9.2)],.05,23,2)
    shoal=isl(31,1.85,.5,25,.8); sky=isl(27.5,12.85,.45,27,.8); resort=shape([(25.2,15.7),(26.2,15.45),(27.3,15.9),(27.8,16.8),(27.5,17.6),(26.4,17.85),(25.4,17.5),(25.0,16.6)],.05,29,2)
    mirage=isl(30,15,.45,31,.75); iscave=isl(.45,14.45,.4,33,.8)
    isles=[isl(*q) for q in [(27.7,6.6,.18,41),(30.2,6.7,.16,42),(31.4,7.0,.14,43),(34.2,7.1,.2,44),(31.6,9.6,.2,45),(32.0,10.6,.15,46),(34.0,13.1,.18,47),(17.3,14.7,.16,49),(19.9,14.6,.22,50),(20.6,13.4,.18,51),(1.9,16.6,.12,53),(5.2,18.7,.12,54),(8.0,17.6,.14,55),(28.2,3.6,.2,56)]]
    land=unary_union([main,dewford,moss,pyre,crater,grande,shoal,sky,resort,mirage,iscave]+isles)
    lakes=unary_union([bay103,isl(4.0,2.2,.26,62),isl(10.35,5.95,.36,63,1.2),isl(20.6,.55,.3,64,.7),isl(21,3.0,.28,65,.7),isl(2.2,9.7,.3,66,.7),isl(8.5,8.0,.2,67,.6),isl(5.2,11.9,.18,68,.6),isl(3.3,13.15,.16,69,.6),isl(12.0,10.75,.28,70,.8),isl(12.1,9.45,.25,71,.6),isl(21.5,3.85,.17,72,.7)]).intersection(main)
    riverline=LineString(chaikin([(17.2,-1.2),(17.0,-.3),(16.3,.5),(16.0,1.4),(15.2,2.2),(14.85,3.2),(15.05,4.2),(14.8,5.2),(14.95,6.1),(14.5,6.8),(13.6,7.3)],2,False)); river=riverline.buffer(.13)  # beside Route 119, down to the sea at Route 118
    water=unary_union([lakes,river.intersection(main),lagoon])
    dry=land.difference(water)
    desert=shape([(10.25,1.5),(11.2,1.25),(12.5,1.35),(12.75,2.4),(12.7,3.9),(12.4,4.65),(11.3,4.55),(10.4,4.3),(10.35,2.9)],.05,81,2).intersection(dry)
    ash=shape([(4.0,-.35),(6,-.55),(9,-.55),(10.2,-.2),(10.2,1.1),(9.0,1.35),(6.5,1.4),(4.2,1.1)],.05,83,2).intersection(dry)
    forest=unary_union([shape(q,.06,90+i,2) for i,q in enumerate([[(.6,10.1),(3.2,10.0),(3.6,11.2),(3.2,11.9),(.7,11.9)],[(13.3,-.5),(17.6,-.6),(17.6,1.2),(17.0,3.0),(17.0,5.8),(16.4,6.6),(13.8,6.6),(13.4,3)],
     [(17.7,-.6),(19.6,-.6),(19.4,1.0),(17.8,1.3)],[(17.6,5.9),(20.4,5.9),(20.6,6.7),(17.6,6.8)],[(3.8,10.4),(6.0,10.2),(6.1,11.6),(3.9,11.7)],[(7.4,13.0),(9.6,12.9),(9.8,14.6),(7.6,14.8)],[(2.6,8.4),(6.2,8.5),(6.4,9.6),(2.8,9.6)],[(16.6,8.0),(20,8.0),(20,8.3),(16.6,8.3)],[(26.3,15.8),(27.4,16.2),(27.3,16.6),(26.4,16.5)]])]).intersection(dry)
    MT=[[(-.3,-1.6),(23,-1.6),(22.6,-.55),(20,-.65),(17.5,-.75),(13,-.75),(10,-.7),(6,-.75),(3,-.6),(1.4,-.2),(1.3,1.4),(2.2,2.9),(2.4,4.4),(2.2,5.6),(2.2,6.7),(1.95,6.6),(1.9,5.0),(1.0,4.6),(.5,4.0),(-.3,1)],
     [(3.4,3.2),(4.6,1.8),(6.6,1.6),(8.6,1.55),(8.9,2.4),(9.0,3.5),(9.1,4.6),(9.9,4.9),(10.0,6.2),(9.4,6.9),(7.6,5.9),(5.8,6.7),(4.0,6.7),(3.0,5.8)],
     [(12.95,-.8),(13.3,2),(13.2,5),(13.0,6.6),(11.6,6.7),(11.8,5.3),(12.9,4.6)],[(16.9,3.6),(18.0,1.7),(19.3,2.7),(20.6,3.0),(21.6,4.6),(22,5.3),(20.6,5.8),(17.3,5.7)],
     [(21.6,1.6),(22.8,1.7),(23,2.2),(22.2,2.7),(21.4,2.4)],[(7.2,8.5),(9.9,8.5),(10.1,10.2),(8.6,10.4),(7.0,9.8)]]
    mtn=unary_union([shape(q,.07,110+i,2) for i,q in enumerate(MT)]).intersection(dry)
    clear=unary_union([Point(P(k)).buffer(.42) for k in HPOS]+[LineString([P(a_),P(b_)]).buffer(.2) for a_,b_ in HLINKS]).difference(unary_union([Point(P(k)).buffer(.5) for k in('meteorFalls1F','mtChimney','jaggedPass','magmaHideout','fieryPath','rusturfTunnel','mirageTower','ancientTomb','scorchedSlab')]))
    mtn=unary_union([mtn.difference(clear),crater.difference(lagoon.buffer(.3)),grande.intersection(box(34,8.0,37,11.3)),pyre.buffer(-.1),isl(2,18.05,.45,120,.6),isl(7.5,1.6,.85,121,.8),shoal.buffer(-.1),sky.buffer(-.1),iscave.buffer(-.08),shape([(33.4,4.4),(34.2,4.6),(34.3,5.2),(33.7,5.0)],.03,122,2)]).intersection(dry).difference(desert)
    forest=forest.difference(mtn).difference(desert)
    return dict(land=land,water=water,desert=desert,ash=ash,forest=forest,mtn=mtn,lagoon=lagoon,ponds=unary_union([lakes,lagoon]),streams=[(list(riverline.coords),.26)])

# ------------------------------------------------------------------ the live map's own shapes, read from tools/map_build.py
def live_map():
    path=os.path.join(ROOT,'tools','map_build.py'); src=open(path,encoding='utf-8').read()
    write="open(os.path.join(ROOT, 'mapart.js'), 'w', encoding='utf-8').write(js)"
    assert src.count(write)==1,'map_build.py changed: check how it writes mapart.js before running this'
    g={'__name__':'map_build','__file__':path}; argv,sys.argv=sys.argv,['map_build.py']
    try:
        with contextlib.redirect_stdout(io.StringIO()): exec(compile(src.replace(write,'pass'),path,'exec'),g)
    finally: sys.argv=argv
    return g
g=live_map(); hidden=set(g['HIDDEN'])
B={k:g[k] for k in('land','mtn','forest','fall','water_in','ICEP','SUMMIT')}
# rivers are lines with a width, lakes are shapes; both are cut out of the land like the sea (see WATER below)
curve=lambda pts:list(LineString(g['chaikin'](pts,2,closed=False)).coords)
B['streams']=[(list(q.coords),.14) for q in g['rivers']+[g['R45']]]+[(curve(CERULEAN_RIVER),.2),(curve(POWER_PLANT_RIVER),.2)]
B['ponds']=unary_union([Point(105.25,89.5).buffer(.2),Point(105.3,94.72).buffer(.2),Point(109.5,94.3).buffer(.16),Point(95.0,94.85).buffer(.2),g['shape'](RAGE_LAKE,.03,61,2)])
B.update(pos={k:v for k,v in g['POS'].items() if k not in hidden and k not in g['HOENN']},sea=set(g['SEA']),edges={k:(v['r'],v['b']) for k,v in g['EDGE'].items()},links=[(a,b) for a,b in g['edges']],lanes=dict(g['LANES'],pieces=[p for p in g['LANES']['pieces'] if g['LANES']['nodes'][p[0]][1]<106 or g['LANES']['nodes'][p[0]][0]>100]),heals={l['locationId'] for l in g['LOCS'] if l.get('heals') and l['region']!='Hoenn'})
H=hoenn_shapes(g['shape'],g['chaikin']); H.update(pos=HPOS,sea=set(HSEA),links=HLINKS,heals=set(HHEALS),lanes=HLANES)
HX,HY=HOENN_AT

# ------------------------------------------------------------------ helpers: S pixels a square, over the box X0..X1, Y0..Y1
S=20; X0,Y0,X1,Y1=-5,31,166,141; W,HT=(X1-X0)*S,(Y1-Y0)*S
px=lambda p:((p[0]-X0)*S,(p[1]-Y0)*S)
def mask(geoms):
    m=np.zeros((HT,W),np.uint8)
    for g in geoms:
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.is_empty or not hasattr(q,'exterior'): continue
            t=np.zeros_like(m) if q.interiors else m
            cv2.fillPoly(t,[np.round((np.array(q.exterior.coords)-[X0,Y0])*S*16).astype(np.int32)],255,shift=4)
            if q.interiors:
                cv2.fillPoly(t,[np.round((np.array(r.coords)-[X0,Y0])*S*16).astype(np.int32) for r in q.interiors],0,shift=4); m|=t
    return m
def sd(m):
    a=cv2.distanceTransform(m,cv2.DIST_L2,5); b=cv2.distanceTransform(255-m,cv2.DIST_L2,5); return (a-b)/S
def fbm(seed,wl,octs=4,g=.5):
    out=np.zeros((HT,W),np.float32); a=1; tot=0; r=np.random.default_rng(seed)
    for o in range(octs):
        c=wl*S/2**o; gh,gw=int(HT/c)+5,int(W/c)+5
        n=r.normal(size=(gh,gw)).astype(np.float32)
        M=np.float32([[1/c,0,1.5+r.random()*.9],[0,1/c,1.5+r.random()*.9]])
        out+=a*cv2.warpAffine(n,M,(W,HT),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT); tot+=a*a; a*=g
    return out/math.sqrt(tot)/.75
YY,XX=np.mgrid[0:HT,0:W].astype(np.float32)
def warp(f,dx,dy): return cv2.remap(f,XX+dx*S,YY+dy*S,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def blobs(L):
    f=np.zeros((HT,W),np.float32)
    for x,y,rx,ry,s in L:
        i0,i1=int(max((x-3*rx-X0)*S,0)),int(min((x+3*rx-X0)*S,W)); j0,j1=int(max((y-3*ry-Y0)*S,0)),int(min((y+3*ry-Y0)*S,HT))
        f[j0:j1,i0:i1]=np.maximum(f[j0:j1,i0:i1],s*np.exp(-(((XX[j0:j1,i0:i1]/S+X0-x)/rx)**2+((YY[j0:j1,i0:i1]/S+Y0-y)/ry)**2)))
    return f
ht=lambda g:translate(g,HX,HY)
hp={k:(x+HX,y+HY) for k,(x,y) in H['pos'].items()}
allpos={**B['pos'],**hp}; seaset=B['sea']|H['sea']|{k for k in B['pos'] if k in('waterLabyrinth',)}
links=[(allpos[a],allpos[b],a in seaset or b in seaset) for a,b in list(B['links'])+list(H['links']) if a in allpos and b in allpos]
# dfix: distance to anything already placed; K: 0 beside a place or road (land held still), 1 in open country
fix=np.full((HT,W),255,np.uint8)
for p in allpos.values(): cv2.circle(fix,tuple(int(v) for v in px(p)),3,0,-1)
for a,b,_ in links: cv2.line(fix,tuple(int(v) for v in px(a)),tuple(int(v) for v in px(b)),0,2)
cv2.circle(fix,tuple(int(v) for v in px((HX+29.5,HY+9.5))),int(1.35*S),0,-1)
dfix=cv2.distanceTransform(fix,cv2.DIST_L2,5)/S
K=ss(dfix,.55,2.6).astype(np.float32)
qs=ss(-sd(mask([box(108,105.6,128,126),box(HX+24.5,HY-1,HX+38,HY+20)])),-.2,1.2); K=K*(.3+.7*qs)
# ------------------------------------------------ land
bland=B['land'].intersection(box(70,88.3,130,130)).difference(box(72,88,83.5,91.7))
hland=ht(H['land'].buffer(.0))
P_=lambda q:Polygon(q).buffer(0)
ctrl=[P_(q) for q in(WEST,GALAR,ARMOR,SINNOH,BATTLE,CAP,MELE,AKALA,ULA,PONI,FARA)]+[bland,hland,ht(P_(HOENN))]+[Point(x,y).buffer(r) for x,y,r in ISLES]
cm=mask(ctrl); s0=sd(cm)
w1x,w1y,w2x,w2y,w3x,w3y=[fbm(i,w,3) for i,w in((1,6),(2,6),(3,2.2),(4,2.2),(5,.75),(6,.75))]
dx=K*(.75*w1x+.42*w2x)+(.05+.13*K)*w3x; dy=K*(.75*w1y+.42*w2y)+(.05+.13*K)*w3y
L=warp(s0,dx,dy)+K*.22*fbm(7,2.6,3)
n=fbm(8,1.5,3); near=ss(s0,-3.2,-1.0)*(1-ss(s0,-.7,-.2)); isl=np.where((K>.9),(n-2.4)*.8,-9)*1.0; L=np.maximum(L,np.where(near>.4,isl,-9))
# keep built land/sea exactly right around places
nl=mask([bland,hland]); snl=sd(nl); c=1-ss(dfix,.3,.95); L=L*(1-c)+(snl+.05*w3x)*c
onl=np.full((HT,W),255,np.uint8); ons=onl.copy()
for k,p in allpos.items():
    if snl[int(px(p)[1]),int(px(p)[0])]>0: cv2.circle(onl,tuple(int(v) for v in px(p)),1,0,-1)
    elif k!='lakeOfRage': cv2.circle(ons,tuple(int(v) for v in px(p)),1,0,-1)
for a,b,sea_ in links:
    if not sea_ and all(snl[int(px(p)[1]),int(px(p)[0])]>0 for p in(a,b)):
        mid=[(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t) for t in np.linspace(0,1,12)]
        if all(snl[int(px(p)[1]),int(px(p)[0])]>.05 for p in mid): cv2.line(onl,tuple(int(v) for v in px(a)),tuple(int(v) for v in px(b)),0,1)
don=cv2.distanceTransform(onl,cv2.DIST_L2,5)/S; dos=cv2.distanceTransform(ons,cv2.DIST_L2,5)/S
L=np.maximum(L,np.minimum(.42-don+.05*w3x,np.where(snl>-.12,9,-9))); L=np.minimum(L,np.maximum(dos-.26,np.where(snl>.0,9,-9)))
lnm=np.full((HT,W),255,np.uint8); N_=B['lanes']['nodes']; LN=[(N_[a],N_[b]) for a,b in B['lanes']['pieces']]+[((x+HX,y+HY),(u+HX,v+HY)) for l in H['lanes'] for (x,y),(u,v) in zip(l,l[1:])]
for a,b in LN: cv2.line(lnm,tuple(int(v) for v in px(a)),tuple(int(v) for v in px(b)),0,1)
L=np.where(snl>-.05,L,np.minimum(L,cv2.distanceTransform(lnm,cv2.DIST_L2,5)/S-.34))
# channels that must stay open
def seg(a,b): m=np.full((HT,W),255,np.uint8); cv2.line(m,tuple(int(v) for v in px(a)),tuple(int(v) for v in px(b)),0,1); return cv2.distanceTransform(m,cv2.DIST_L2,5)/S
for a,b,w in CHANNELS: L=np.minimum(L,seg(a,b)-w+.35*w2x)
bin_=(L>0).astype(np.uint8); nc,lab,st,_=cv2.connectedComponentsWithStats(bin_,connectivity=4)
small=np.isin(lab,[i for i in range(1,nc) if st[i,4]<.035*S*S]); L=np.where(small,-.05,L)
nc,lab,st,_=cv2.connectedComponentsWithStats((L<=0).astype(np.uint8),connectivity=4); big=max(range(1,nc),key=lambda i:st[i,4])
hole=(lab>0)&(lab!=big)&(K>.5); L=np.where(hole,.05,L)
for q in SEA_FIXES: L=np.minimum(L,-sd(mask([Polygon(q)]))+.12*w3x)
e=np.hypot(XX/S+X0-86.08,YY/S+Y0-113.12)+.05*w3x; L=np.minimum(L,np.maximum(.66-e,e-1.0))  # Mt. Pyre stands alone in the water
for q in LAND_FIXES: L=np.maximum(L,sd(mask([Polygon(q).buffer(-.25).buffer(.25)]))+.16*w3x)
land=cv2.morphologyEx((L>0).astype(np.uint8)*255,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(4,4)))
land=np.maximum(land,((c>.5)&(L>0)).astype(np.uint8)*255); SDL=sd(land); L=cv2.GaussianBlur(SDL.astype(np.float32),(0,0),1.3)
# ------------------------------------------------ height
def ridges(RR,ox=0,oy=0):
    f=np.full((HT,W),-3,np.float32)
    for R_ in RR:
        for (x0,y0,w0,h0),(x1,y1,w1,h1) in zip(R_,R_[1:]):
            k=max(1,int(math.hypot(x1-x0,y1-y0)/.3))
            for i in range(k+1):
                t=i/k; x,y,w,h=x0+(x1-x0)*t+ox,y0+(y1-y0)*t+oy,w0+(w1-w0)*t,h0+(h1-h0)*t; r=w*2.6
                i0,i1=int(max((x-r-X0)*S,0)),int(min((x+r-X0)*S,W)); j0,j1=int(max((y-r-Y0)*S,0)),int(min((y+r-Y0)*S,HT))
                if i1<=i0 or j1<=j0: continue
                d=np.hypot(XX[j0:j1,i0:i1]/S+X0-x,YY[j0:j1,i0:i1]/S+Y0-y)/w
                f[j0:j1,i0:i1]=np.maximum(f[j0:j1,i0:i1],h*(1-d))
    return f
m=np.maximum(ridges(RANGES),ridges(HRANGES,HX,HY))
r1=1-2*np.abs(fbm(20,3.0,3))*.62
m=warp(m,.62*fbm(21,3.4,3)+.22*fbm(23,1.0,2),.62*fbm(22,3.4,3)+.22*fbm(24,1.0,2))
m=m+np.where(m>-.8,.21*r1+.13*fbm(25,1.2,3),0)
hm=H['mtn'].difference(box(1.0,-3,24,-.25)).difference(box(-3,-3,1.2,3.6))
soft=ss(dfix,.22,1.0); wx=soft*(.34*fbm(26,1.7,3)+.10*w3x); wy=soft*(.34*fbm(27,1.7,3)+.10*w3y)
bm=unary_union([B['mtn'],ht(hm)]); sm=warp(sd(mask([bm])),wx,wy)
core=.2+np.where(sm>0,np.minimum(sm*.55,.75),sm*1.4)+.03*w3x
kc=ss(dfix,.9,2.4)*ss(np.hypot(XX/S+X0-108.4,YY/S+Y0-89.0),1.2,3.2)
incore=(sd(mask([box(76.5,83.0,130,126),box(HX-3.5,HY-5,HX+38,HY+20)]))>0)
m=np.where(incore,m*kc+core*(1-kc),m)
m=np.where(incore&(kc>0),np.maximum(m,np.where((sm>.1)&(dfix<2.8),core*.9*(1-ss(dfix,1.6,2.8)),-3)),m)
m=np.where((m<.2),m,m*ss(SDL,.02,.5))
crater=CRATER; rc=np.hypot(XX/S+X0-crater[0],YY/S+Y0-crater[1])+.28*fbm(30,2.0,3)
rim=1.05-np.abs(rc-3.1)/1.25; m=np.where(rc<5,np.maximum(m,rim*.95),m); pit=1.95-rc
# ------------------------------------------------ lakes, rivers
lk=np.full((HT,W),-1,np.float32); wn=fbm(31,1.1,3)
for x,y,rx,ry in LAKES:
    lk=np.maximum(lk,1-np.hypot((XX/S+X0-x)/rx,(YY/S+Y0-y)/ry)+.22*wn)
lk=np.where(L>.35,lk,-1); 
canal=np.full((HT,W),9,np.float32)
for C_ in CANALS:
    q=np.full((HT,W),255,np.uint8); cv2.polylines(q,[np.array([px(p) for p in C_],np.int32)],False,0,1); canal=np.minimum(canal,cv2.distanceTransform(q,cv2.DIST_L2,5)/S)
canal=warp(canal,.35*w2x,.35*w2y); cw=np.clip(.16+.02*((YY/S+Y0)-98),.14,.42)
E_=.10*np.minimum(SDL,5)+2.6*np.clip(m-.05,0,2)+.36*fbm(33,4.5,4)+.16*fbm(34,1.1,2)-np.where(canal<1.6,(1.6-canal)*.9,0)-np.where(lk>0,.5,0)
q=5; h_,w_=HT//q,W//q; e=cv2.resize(E_,(w_,h_),interpolation=cv2.INTER_AREA); ld=cv2.resize(land,(w_,h_),interpolation=cv2.INTER_AREA)>127
par=np.full(h_*w_,-1,np.int64); done=~ld.copy(); pq=[]; order=[]
bd=cv2.dilate((~ld).astype(np.uint8),np.ones((3,3)))>0
for j,i in zip(*np.nonzero(bd&ld)): heapq.heappush(pq,(max(e[j,i],-9),j,i,-1))
rnd=cv2.resize(np.abs(fbm(35,.9,2)),(w_,h_)); rnd=.0015+.05*rnd*rnd
while pq:
    z,j,i,p=heapq.heappop(pq)
    if done[j,i]: continue
    done[j,i]=True; par[j*w_+i]=p; order.append(j*w_+i)
    for a in(-1,0,1):
        for b in(-1,0,1):
            u,v=j+a,i+b
            if (a or b) and 0<=u<h_ and 0<=v<w_ and not done[u,v]: heapq.heappush(pq,(max(z+rnd[u,v]*(1.414 if a and b else 1),e[u,v]),u,v,j*w_+i))
ms=cv2.resize(m,(w_,h_),interpolation=cv2.INTER_AREA).ravel(); dr=cv2.resize(blobs(DRY),(w_,h_)).ravel()
acc=np.maximum(.55+1.6*np.clip(ms,0,1.2)-.7*np.clip(dr,0,1),.02)
for o in reversed(order):
    if par[o]>=0: acc[par[o]]+=acc[o]
kk=cv2.resize(np.where(incore,ss(dfix,1.6,2.2),1).astype(np.float32),(w_,h_)).ravel()
TH=95; kids={}
for o in order:
    if acc[o]>TH and par[o]>=0: kids.setdefault(par[o],[]).append(o)
roots=[o for o in order if par[o]<0 and acc[o]>TH*1.25]
rivers=[]
def pt(o): j,i=divmod(o,w_); return ((i+.5)*q/S+X0,(j+.5)*q/S+Y0)
stack=[(r,None) for r in roots]
while stack:
    o,pre=stack.pop(); path=[pre] if pre is not None else []
    while True:
        path.append(o); ks=sorted(kids.get(o,[]),key=lambda k:-acc[k])
        if not ks: break
        for k in ks[1:]: stack.append((k,o))
        o=ks[0]
    path=[o for o in path if math.hypot(pt(o)[0]-crater[0],pt(o)[1]-crater[1])>3.7]
    if len(path)>11 and np.mean(kk[path])>.93: rivers.append([(*pt(o),float(acc[o])) for o in path])
# ------------------------------------------------ climate
sn=blobs(COLD)*1.0+.34*np.clip(m,0,1.6)+.16*fbm(40,2.4,4)-.86; sn=np.where(SDL>.0,sn,-1)
SNX=1.05-np.hypot((XX/S+X0-B['SUMMIT'][0])/1.25,(YY/S+Y0-B['SUMMIT'][1]+.15))+.22*fbm(44,.9,3)
dry0=blobs(DRY); dn=fbm(41,3.0,4); dy_=dry0+(.06+.2*np.clip(dry0*2,0,1))*dn
hd=warp(sd(mask([ht(H['desert'])])),wx,wy); ash=warp(sd(mask([ht(H['ash'])])),wx*1.5,wy*1.5)
sin_=-sd(mask([box(76.5,83.0,130,126),box(HX-3.5,HY-5,HX+38,HY+20)])); sn=np.maximum(np.minimum(sn,sin_),np.maximum(np.minimum(SNX,(sm-.05)*1.5),np.minimum(sd(mask([B['ICEP']])),sm))); sand=np.maximum(hd,np.minimum(dy_-.80,sin_)); scrub=np.minimum(dy_-.46,sin_)
fo=blobs(WET)+.52*fbm(42,2.7,4)-.92-np.clip(dy_,0,1)*.9-np.where(sn>-.1,.35,0)
kf=ss(dfix,1.3,2.2)
bf=warp(sd(mask([B['forest'],ht(H['forest'])])),wx*1.5,wy*1.5)
bf=bf+(.55*fbm(46,1.3,3)-.12)*ss(-np.abs(YY/S+Y0-120.7),-1.0,-.3)*ss(-np.abs(XX/S+X0-122.8),-1.8,-1.3)  # Six Island: no straight forest edge
fo=np.where(incore,np.maximum(fo-2*(1-kf),bf),fo)
fo=np.minimum(fo,np.minimum((.16-m)*3,SDL-.12)); fo=np.minimum(fo,-lk*2)
grassn=fbm(43,5.0,4)+.12*np.clip(m,-1,.2)*3
canal=canal-cw
# checks: every land place on land, every sea place in water. Left out on purpose: bridges, the Lake of Rage, Pacifidlog's rafts, and Seafoam's west dot, which touches its island on the live map too
lb=[(a,b) for a,b in LN if sum(L[int(px((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))[1]),int(px((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))[0])]>0 for t in np.linspace(.06,.94,60))>2]; print('ship lanes over land:',lb)
bad=[k for k,p in allpos.items() if (L[int(px(p)[1]),int(px(p)[0])]>0)==(k in seaset)]
OVER_WATER={'route12','route13','route17','seafoamIslandsW','lakeOfRage','pacifidlogTown'}; print('places on the wrong side of the coast:',[k for k in bad if k not in OVER_WATER])

# ------------------------------------------------------------------ drawing, in the live map's colours
hexc=lambda c:np.array([int(c[i:i+2],16) for i in(5,3,1)],np.float32)
img=np.empty((HT,W,3),np.float32); img[:]=hexc('#2aa6c8')
def cov(f,t=0.0):
    gy,gx=np.gradient(f.astype(np.float32)); g=np.sqrt(gx*gx+gy*gy)+1e-4; return np.clip((f-t)/g+.5,0,1)
def trace(a,rect,tol=.3,minlen=5):
    """Outline of a painted layer inside rect as one SVG path: 0.01-square units from rect's corner, smooth curves."""
    from skimage.measure import find_contours,approximate_polygon
    mg=.6; i0,j0=int((rect[0]-mg-X0)*S),int((rect[1]-mg-Y0)*S); i1,j1=int(i0+(rect[2]+2*mg)*S),int(j0+(rect[3]+2*mg)*S)  # a little past the edge
    b=np.pad(a[max(j0,0):j1,max(i0,0):i1],1); ox=(max(i0,0)/S+X0-rect[0])*100; oy=(max(j0,0)/S+Y0-rect[1])*100; out=[]
    if b.max()<.5: return ''
    for q in find_contours(b.astype(np.float32),.5):
        if len(q)<minlen: continue
        q=approximate_polygon(q,tol)
        if len(q)<4: continue
        x=np.round((q[:,1]-.5)*100/S+ox).astype(int)[:-1]; y=np.round((q[:,0]-.5)*100/S+oy).astype(int)[:-1]
        k=np.r_[True,(np.diff(x)!=0)|(np.diff(y)!=0)]; x,y=x[k],y[k]
        if len(x)<3: continue
        mx=np.round((x+np.roll(x,-1))/2).astype(int); my=np.round((y+np.roll(y,-1))/2).astype(int)  # curves through the middle of each edge
        cx,cy=mx[0],my[0]; o=[]
        for t in list(range(1,len(x)))+[0]: o.append(f'{x[t]-cx} {y[t]-cy} {mx[t]-cx} {my[t]-cy}'); cx,cy=mx[t],my[t]
        out.append(f'M{mx[0]} {my[0]}q'+' '.join(o).replace(' -','-')+'z')
    return ''.join(out)
LAYERS=[]  # --game: each painted layer as (colour, path)
def paint(a,c):
    if GAME:
        d=trace(a,GAME)
        if d: LAYERS.append((c,d))
    a=a[...,None]; img[:]=img*(1-a)+hexc(c)*a
def nz(wl,seed):
    r=np.random.default_rng(seed); o=0
    for k,a in((1,1),(2,.5),(4,.25)):
        c=wl*S/k; n=r.normal(size=(int(HT/c)+5,int(W/c)+5)).astype(np.float32); o=o+a*cv2.warpAffine(n,np.float32([[1/c,0,1.6],[0,1/c,1.6]]),(W,HT),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REFLECT)
    return o/1.1
at=lambda f,x,y:f[min(max(int((y-Y0)*S),0),HT-1),min(max(int((x-X0)*S),0),W-1)]
# ---- WATER: rivers and lakes are cut out of the land, so they share the sea's colours and open into it with no seam
def chaik(p,n=2):
    for _ in range(n):
        o=[p[0]]
        for a,b in zip(p,p[1:]): o+=[tuple(.75*u+.25*v for u,v in zip(a,b)),tuple(.25*u+.75*v for u,v in zip(a,b))]
        p=o+[p[-1]]
    return p
nosea=cv2.distanceTransformWithLabels((L>0).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
_yy,_xx=np.nonzero(L<=0); _lab=nosea[1][_yy,_xx]; SEAX=np.zeros(nosea[1].max()+1,np.int32); SEAY=SEAX.copy(); SEAX[_lab]=_xx; SEAY[_lab]=_yy
def mouth(x,y):  # nearest sea to a river's last point
    j,i=min(max(int((y-Y0)*S),0),HT-1),min(max(int((x-X0)*S),0),W-1); k=nosea[1][j,i]; return SEAX[k]/S+X0,SEAY[k]/S+Y0,nosea[0][j,i]/S
RV=[]
for r in rivers:
    q=[r[0]]+r[1:-1][::2]+[r[-1]]; 
    if at(L,*r[0][:2])>0:
        (x,y,a)=r[0]; (u,v,_)=r[min(3,len(r)-1)]; d=math.hypot(x-u,y-v) or 1; mx,my,md=mouth(x,y)
        q=[(x+(x-u)/d*.45,y+(y-v)/d*.45,a)]+q if md<.4 or md>2.5 else [(mx+(mx-x)*.15/md,my+(my-y)*.15/md,a),((x+mx)/2+.12,(y+my)/2-.05,a)]+q
    RV.append(chaik(q,3))
def wid(a): return min(.04+.0062*math.sqrt(max(a-80,0)),.2)
LSEA,SDSEA=L,SDL; WF=np.full((HT,W),-9,np.float32)
def cut(x,y,rad):
    q=rad+.8; i0,i1=int(max((x-q-X0)*S,0)),int(min((x+q-X0)*S,W)); j0,j1=int(max((y-q-Y0)*S,0)),int(min((y+q-Y0)*S,HT))
    if i1>i0 and j1>j0: WF[j0:j1,i0:i1]=np.maximum(WF[j0:j1,i0:i1],rad-np.hypot((XX[j0:j1,i0:i1]+.5)/S+X0-x,(YY[j0:j1,i0:i1]+.5)/S+Y0-y))
def carve(pts):  # pts: x, y, width; narrow at the source, opening out where it meets the sea
    far=0
    for (x,y,w),(u,v,w2) in zip(pts,pts[1:]):
        d=math.hypot(u-x,v-y); n=max(1,int(d/.04))
        for q in range(n):
            t=q/n; X,Y=x+(u-x)*t,y+(v-y)*t; e=max(at(SDSEA,X,Y),0); cut(X,Y,((w+(w2-w)*t)/2)*(1+1.3*math.exp(-(e/.28)**2)))
for r in RV:
    n=len(r); carve([(x,y,max(wid(a),.09)*(1.15 if a>400 else 1)*min(1,.45+(n-1-i)/max(n*.3,1))) for i,(x,y,a) in enumerate(r)])
for pts,w in B['streams']+[([(x+HX,y+HY) for x,y in q],w) for q,w in H['streams']]: carve([(x,y,w) for x,y in pts])
WF=np.maximum(WF,sd(mask([B['ponds'],translate(H['ponds'],HX,HY)]))); WF=np.maximum(WF,np.maximum(lk*.6,-canal))
L=np.minimum(LSEA,-cv2.GaussianBlur(WF,(0,0),.8)); SDL=cv2.GaussianBlur(sd((L>0).astype(np.uint8)*255).astype(np.float32),(0,0),1.0)
# ---- no slivers: thin threads of mountain, foothill or wood are dropped, narrow gaps in the sea shades are filled
disc=lambda q:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*q+1,2*q+1))
def solid(f,t,q,small=.12,edge=.09):
    o=cv2.morphologyEx((f>t).astype(np.uint8),cv2.MORPH_OPEN,disc(q)); n_,lb,st_,_=cv2.connectedComponentsWithStats(o); o=np.isin(lb,[i for i in range(1,n_) if st_[i,4]>small*S*S]).astype(np.uint8)*255
    return np.minimum(f,t+(sd(o)+edge)*1.2)
m0=m; m=solid(m,.185,3); m=np.minimum(m,np.maximum(.03,solid(m,.04,3)))
for k in('shoalCave','skyPillar1F','islandCave','lostCave','alteringCave'):  # caves on tiny islands keep their rock
    x,y=allpos[k]; e=np.hypot(XX/S+X0-x,YY/S+Y0-y); m=np.where(e<.8,np.maximum(m,np.minimum(.34-e+.05*w3x,.4)+.2),m)
fo=solid(fo,0,3,.15)
calm=lambda f,q=9:cv2.GaussianBlur(cv2.morphologyEx(cv2.morphologyEx(f.astype(np.float32),cv2.MORPH_CLOSE,disc(q)),cv2.MORPH_OPEN,disc(q)),(0,0),2.5)
# ---- sea: deep basins, shelf, shallows
s=calm(SDL+.9*nz(6,1)); deep=nz(17,2)
paint(cov(np.minimum(-s-4.2,deep*2+.6)),'#259dc1'); paint(cov(np.minimum(-s-6.0,deep*2-.5)),'#2093b8'); paint(cov(np.minimum(-s-7.2,deep*2-1.7)),'#1b88ad')
paint(cov(calm(SDL+1.75+.55*nz(3,3))),'#33b0cf'); paint(cov(calm(SDL+.42,5)),'#4ab6d6'); paint(cov(SDL+.17),'#69c7de')
A=cov(L); LA=lambda f,t=0.:cov(f,t)*A
paint(A,'#6cc04a'); 
paint(LA(np.minimum(grassn-.55,SDL-.15)),'#7bc957'); paint(LA(np.minimum(-grassn-.65,SDL-.15)),'#62b545')
bn=nz(2.4,4); bank=ss(-WF,.12,.5)  # sand on the sea coast only: it thins to a point at each end, and stops at a river mouth
bw=.17*ss(bn,-.05,.75)*bank*ss(-m,-.14,-.04); beach=np.minimum(cv2.GaussianBlur(np.where(bw>.04,bw,-.05).astype(np.float32),(0,0),2)-SDSEA,-sn); beach=solid(beach,0,2,.12,.03); beach=np.where(np.hypot(XX/S+X0-112.05,YY/S+Y0-114.0)<1.05,-1,beach); paint(LA(beach),'#ecd79b')
paint(LA(scrub),'#a3c35a'); paint(LA(scrub,.17),'#c3cb6c'); paint(LA(sand),'#ecd08a'); paint(LA(np.minimum(sand-.2,nz(1.6,6)-.2)),'#e2c077')
paint(LA(ash),'#b9bda6')
hill=np.minimum(m-.04,.9); paint(LA(hill),'#93bb50')
paint(LA(np.minimum(np.where(scrub>.0,m-.05,-1),1)),'#d2bd6e')
paint(LA(fo),'#2f7d2e'); paint(LA(fo,.03),'#46a03e')
e1=cov(m,.185)*A; paint(e1,'#a8823f'); paint(LA(m,.215),'#d6b462'); paint(LA(m,.42),'#cba25a'); paint(LA(m,.66),'#bd9150'); paint(LA(m,.95),'#a98a62')
paint(LA(sn),'#c3d2dc'); paint(LA(sn,.03),'#edf3f6'); paint(LA(np.minimum(sn-.05,m-.35)),'#dfe8ee')
# Paldea's Great Crater
paint(LA(pit),'#4f3a58'); paint(LA(pit,.12),'#7b5a86'); paint(LA(pit,.6),'#927ab4'); paint(LA(pit,1.15),'#a98bd0')
u8=np.clip(img,0,255).astype(np.uint8)
buf=np.dstack([u8,np.full((HT,W),255,np.uint8)]).copy()
sf=cairo.ImageSurface.create_for_data(memoryview(buf).cast("B"),cairo.FORMAT_ARGB32,W,HT,W*4); c=cairo.Context(sf); c.scale(S,S); c.translate(-X0,-Y0)
def rgb(h,a=1): c.set_source_rgba(int(h[1:3],16)/255,int(h[3:5],16)/255,int(h[5:7],16)/255,a)
def geom(g):
    for q in(g.geoms if hasattr(g,'geoms') else [g]):
        if hasattr(q,'exterior') and not q.is_empty:
            for r in [q.exterior]+list(q.interiors):
                P=list(r.coords); c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.close_path()
def fillg(g,col,st=None,w=.03):
    if g.is_empty: return
    geom(g); rgb(col); c.fill_preserve() if st else c.fill()
    if st: rgb(st); c.set_line_width(w); c.stroke()
c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
ht=lambda g:translate(g,HX,HY)
# ---- symbols
rr=random.Random(3); wet=np.maximum(SDL,0); rm=np.zeros((HT,W),np.uint8)
def jit(step,j,seed):
    q=random.Random(seed); y=Y0; n=0
    while y<Y1:
        x=X0+(step/2 if n%2 else 0)
        while x<X1:
            yield x+q.uniform(-j,j)*step,y+q.uniform(-j,j)*step
            x+=step
        y+=step*.84; n+=1
lerp=lambda a,b,t:'#%02x%02x%02x'%tuple(round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in(1,3,5))
def tri(x,y,w,h,l,d,k,cap=0):
    c.move_to(x-w,y+h/2); c.line_to(x,y-h/2); c.line_to(x+w*.12,y+h/2); c.close_path(); rgb(l); c.fill()
    c.move_to(x,y-h/2); c.line_to(x+w,y+h/2); c.line_to(x+w*.12,y+h/2); c.close_path(); rgb(d); c.fill()
    if cap>0:
        q=cap; c.move_to(x,y-h/2); c.line_to(x-w*q,y-h/2+h*q); c.line_to(x-w*q*.3,y-h/2+h*q*.8); c.line_to(x+w*q*.1,y-h/2+h*q*1.15); c.line_to(x+w*q*.5,y-h/2+h*q*.85); c.line_to(x+w*q,y-h/2+h*q); c.close_path(); rgb('#f6fafc'); c.fill()
    c.move_to(x-w,y+h/2); c.line_to(x,y-h/2); c.line_to(x+w,y+h/2); rgb(k,.8); c.set_line_width(.022); c.stroke()
items=[]
SX,SY=B['SUMMIT']
for x,y in jit(.36,.36,41):
    h=at(m,x,y)
    if h<.25 or at(L,x,y)<=.05 or at(pit,x,y)>-.1 or at(wet,x,y)<.16 or rm[min(int((y-Y0)*S),HT-1),min(int((x-X0)*S),W-1)]: continue
    if at(dfix,x,y)<.24: continue
    big=min(max((h-.25)/.9,0),1.15); p=.55+.45*big
    if rr.random()>p+.25: continue
    s=(.72+1.25*big**1.25)*rr.uniform(.85,1.18); ds=math.hypot(x-SX,y-SY)
    if ds<.75: continue
    items.append((y+.1*s,0,x,y,s,at(sn,x,y),h))
items.append((SY+.62,4,SX,SY,1,-1,2.2))
for (x,y,s) in VOLCANOES: items.append((y+.2,3,x,y,s,-1,1.5))
for x,y in jit(.215,.4,43):
    f=at(fo,x,y)
    if f<.02 or at(L,x,y)<.1 or at(wet,x,y)<.15 or at(dfix,x,y)<.2 or rm[min(int((y-Y0)*S),HT-1),min(int((x-X0)*S),W-1)]: continue
    items.append((y+.05,1,x,y,rr.uniform(.85,1.15),at(sn,x,y),f))
for x,y in jit(.62,.45,44): # lone trees thinning out from the woods
    f=at(fo,x,y)
    if -.42<f<-.02 and at(m,x,y)<.12 and at(L,x,y)>.2 and at(scrub,x,y)<0 and at(wet,x,y)>.15 and at(dfix,x,y)>.45 and rr.random()<.55+f: items.append((y+.05,1,x,y,rr.uniform(.8,1.05),at(sn,x,y),f))
fall=B['fall']
for x,y in jit(.55,.4,45):
    if at(sand,x,y)>.08 and at(m,x,y)<.15 and at(dfix,x,y)>.3: items.append((y,2,x,y,1,0,0))
items.sort()
for _,k,x,y,s_,q,h in items:
    if k==0:
        w,hh=.15*s_,.21*s_*(1.18 if h>1 else 1)
        if q>0: tri(x,y,w,hh,'#ffffff','#b9c8d3','#7d8f9c')
        else:
            t=min(max((h-.75)/.7,0),1); tri(x,y,w,hh,lerp('#ead19a','#d3c8b1',t),lerp('#a97f47','#87796a',t),lerp('#7d5a32','#55585a',t),.5 if h>1.12 else(.34 if h>1.0 else 0))
    elif k==1:
        r=.078*s_
        if q>0: a,b='#6f97a0','#dfeef2'
        elif 91.5<x<99.8 and 83<y<89.5 and fall.buffer(.3).contains(Point(x,y)):
            t=min(max((x-96.3)/3.2,0),1); pal=rr.choice([('#9a561f','#d98a38'),('#93681d','#cfa23c'),('#8e4423','#c7683a')]); a,b=lerp(pal[0],'#2f7d2e',t),lerp(pal[1],'#4fae46',t)
        else: a,b='#2a7430',rr.choice(['#4fae46','#48a441','#5ab64f'])
        c.arc(x+.014,y+.022,r*1.12,0,6.3); rgb(a); c.fill(); c.arc(x,y,r*.92,0,6.3); rgb(b); c.fill()
    elif k==4: tri(x,y,.78,1.35,'#e6e9ea','#8d99a3','#4f5b66',.62)
    elif k==2: c.move_to(x-.11,y); c.curve_to(x-.04,y-.07,x+.05,y-.07,x+.11,y); rgb('#c9a85a'); c.set_line_width(.025); c.stroke()
    else:
        w,hh=.2*s_,.2*s_; tri(x,y,w,hh,'#c9967a','#8a5240','#5e2f22'); c.move_to(x-w*.3,y-hh*.2); c.line_to(x-w*.12,y-hh*.5); c.line_to(x+w*.12,y-hh*.5); c.line_to(x+w*.3,y-hh*.2); c.line_to(x,y-hh*.34); c.close_path(); rgb('#e4552f'); c.fill()
# ---- roads and places already drawn
for k,(r,b) in B['edges'].items():
    for gs in r:
        P=list(gs.coords); c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; rgb('#c9a96a'); c.set_line_width(.2); c.stroke_preserve(); rgb('#ead9ae'); c.set_line_width(.14); c.stroke()
    for gs in b:
        P=list(gs.coords); c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; rgb('#7d5a32'); c.set_line_width(.2); c.stroke_preserve(); rgb('#c79a62'); c.set_line_width(.13); c.stroke()
for a,b in H['links']:
    if a in H['sea'] or b in H['sea']: continue
    (x,y),(u,v)=hp[a],hp[b]; c.move_to(x,y); c.line_to(u,v); rgb('#c9a96a'); c.set_line_width(.2); c.stroke_preserve(); rgb('#ead9ae'); c.set_line_width(.14); c.stroke()
def town(x,y,s,seed):
    q=random.Random(seed); n=int(s*13)
    c.save(); c.translate(x,y); c.scale(s,s*.8); c.arc(0,0,.62,0,6.3); c.restore(); rgb('#e6dab6'); c.fill()
    bl=sorted([(q.gauss(0,.24)*s,q.gauss(0,.19)*s) for _ in range(n)],key=lambda p:p[1])
    for u,v in bl:
        w=q.uniform(.12,.18); h=w*q.uniform(.8,1.3); rgb('#f4efe0'); c.rectangle(x+u-w/2,y+v-h/2,w,h); c.fill(); rgb(q.choice(['#d9534f','#5b8fd6','#e8a33d','#c76b9a','#8a6fc0','#d9534f'])); c.rectangle(x+u-w/2-.01,y+v-h/2-.03,w+.02,h*.5); c.fill()
for i,(x,y,s) in enumerate(CITY): town(x,y,s,i)
for k,(x,y) in allpos.items():
    hl=k in B['heals'] or k in H['heals']; c.arc(x,y,.17,0,6.3); rgb('#e8a33d' if hl else '#ffffff'); c.fill_preserve(); rgb('#14324a'); c.set_line_width(.05); c.stroke()
if NAMES:
    c.save(); bx,by,bw_,bh,ra=6.5,129.2,31,10.3,3.6
    c.new_path(); c.arc(bx+bw_-ra,by+ra,ra,-math.pi/2,0); c.arc(bx+bw_-ra,by+bh-ra,ra,0,math.pi/2); c.arc(bx+ra,by+bh-ra,ra,math.pi/2,math.pi); c.arc(bx+ra,by+ra,ra,math.pi,1.5*math.pi); c.close_path()
    rgb('#1b8fb3',.35); c.fill_preserve(); rgb('#dff3fa'); c.set_line_width(.22); c.set_dash([.8,.6]); c.stroke(); c.restore(); c.set_dash([])
    x,y=56.2,125.4; c.arc(x,y,1.25,0,6.3); rgb('#69c7de'); c.fill(); c.arc(x,y,.95,0,6.3); rgb('#e8eef4'); c.fill_preserve(); rgb('#5b6f86'); c.set_line_width(.12); c.stroke(); c.arc(x,y,.5,0,6.3); rgb('#5b8fd6'); c.fill()
    c.rectangle(148.4,89.6,1.5,1.0); rgb('#f4f7fa'); c.fill_preserve(); rgb('#8fa3b3'); c.set_line_width(.12); c.stroke()
    def lab(t,x,y,s,col,it=False,a='m'):
        c.select_font_face('DejaVu Sans',cairo.FONT_SLANT_OBLIQUE if it else cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD); c.set_font_size(s)
        e=c.text_extents(t); x-={'m':e[2]/2,'l':0,'r':e[2]}[a]; c.move_to(x,y); c.text_path(t); rgb('#14324a'); c.set_line_width(s*.17); c.stroke_preserve(); rgb(col); c.fill()
    for q in LAB: lab(*q)
    for x,col,t in((112,BUILT,'Built'),(122.8,NEXT,'Next'),(133,LATER,'Later'),(144.2,SCENE,'Scenery only')):
        c.arc(x,137.6,.9,0,6.3); rgb(col); c.fill_preserve(); rgb('#14324a'); c.set_line_width(.2); c.stroke(); lab(t,x+1.6,138.4,2.2,'#ffffff',False,'l')
if not GAME:
    sf.flush(); out=buf[:,:,:3]; cv2.imwrite(ARGS[0],out)
    print('wrote',ARGS[0],'%dx%d'%(W,HT))

# ------------------------------------------------------------------ --game: the same land as shapes for mapart.js
if GAME:
    rr=random.Random(3); R=GAME; uses=[]
    def peak(l,d,k,cap):
        s=f'<path d="M-1 .5 0-.5 .12 .5z" fill="{l}"/><path d="M0-.5 1 .5 .12 .5z" fill="{d}"/>'
        if cap: q=cap; s+=f'<path d="M0-.5 {-q:.2f} {-.5+q:.2f} {-q*.3:.2f} {-.5+q*.8:.2f} {q*.1:.2f} {-.5+q*1.15:.2f} {q*.5:.2f} {-.5+q*.85:.2f} {q:.2f} {-.5+q:.2f}z" fill="#f6fafc"/>'
        return s+f'<path d="M-1 .5 0-.5 1 .5" fill="none" stroke="{k}" stroke-opacity=".8" stroke-width=".1"/>'
    SY={}
    def sym(key,make):
        if key not in SY: SY[key]=('s%d'%len(SY),make())
        return SY[key][0]
    SZ=lambda s:round(s*8)/8
    for it in items:
        _,k,x,y,s,q,h=it
        if k==0:
            s=max(SZ(s),.6); w,hh=15*s,21*s*(1.18 if h>1 else 1)
            if q>0: key=('i',s,h>1); f=lambda:(w,hh,peak('#ffffff','#b9c8d3','#7d8f9c',0))
            else:
                t=round(min(max((h-.75)/.7,0),1)*4)/4; cap=.5 if h>1.12 else(.34 if h>1 else 0); key=('m',s,t,cap,h>1)
                f=lambda:(w,hh,peak(lerp('#ead19a','#d3c8b1',t),lerp('#a97f47','#87796a',t),lerp('#7d5a32','#55585a',t),cap))
            i=sym(key,lambda:(lambda a:f'<g transform="scale({a[0]:.1f} {a[1]:.1f})">{a[2]}</g>')(f()))
        elif k==1:
            r=7.8*(1 if s>1 else .9)
            if q>0: a,b='#6f97a0','#dfeef2'
            elif 91.5<x<99.8 and 83<y<89.5 and fall.buffer(.3).contains(Point(x,y)):
                t=round(min(max((x-96.3)/3.2,0),1)*3)/3; p=rr.choice([('#9a561f','#d98a38'),('#93681d','#cfa23c'),('#8e4423','#c7683a')]); a,b=lerp(p[0],'#2f7d2e',t),lerp(p[1],'#4fae46',t)
            else: a,b='#2a7430',rr.choice(['#4fae46','#48a441','#5ab64f'])
            i=sym(('t',r,a,b),lambda:f'<circle cx="1.4" cy="2.2" r="{r*1.12:.1f}" fill="{a}"/><circle r="{r*.92:.1f}" fill="{b}"/>')
        elif k==2: i=sym('d',lambda:'<path d="M-11 0C-4-7 5-7 11 0" fill="none" stroke="#c9a85a" stroke-width="2.5"/>')
        elif k==4: i=sym('silver',lambda:'<g transform="scale(78 135)">'+peak('#e6e9ea','#8d99a3','#4f5b66',.62)+'</g>')
        else: i=sym(('v',s),lambda:f'<g transform="scale({20*s:.1f} {20*s:.1f})">'+peak('#c9967a','#8a5240','#5e2f22',0)+'<path d="M-.3-.2-.12-.5 .12-.5 .3-.2 0-.34z" fill="#e4552f"/></g>')
        if R[0]-.5<x<R[0]+R[2]+.5 and R[1]-.5<y<R[1]+R[3]+.5: uses.append(f'<use href="#{i}" x="{round((x-R[0])*100)}" y="{round((y-R[1])*100)}"/>')
    defs='<defs>'+''.join(f'<symbol id="{i}" overflow="visible">{mk}</symbol>' for i,mk in SY.values())+'</defs>'
    shapes=''.join(f'<path d="{d}" fill="{col}" fill-rule="evenodd"/>' for col,d in LAYERS); at0=f'<g transform="translate({R[0]:g} {R[1]:g}) scale(.01)">'
    terrain=f'<rect x="{R[0]:g}" y="{R[1]:g}" width="{R[2]:g}" height="{R[3]:g}" fill="#2aa6c8"/>{defs}{at0}{shapes}{"".join(uses)}</g>'
    soft=lambda f:trace(cv2.GaussianBlur(f.astype(np.float32),(0,0),1),R,.6,20)  # coast and mountain edges, for the faint outlines in the fog
    lines=f'{at0}<path d="{soft(LSEA>0)}{soft((m>.2)&(LSEA>0))}" fill="none" stroke="#7fa7b8" stroke-width="5"/></g>'
    c_,h_=cv2.findContours((L>0).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); ring=lambda q:[(round(float(x)/S+X0+.025,3),round(float(y)/S+Y0+.025,3)) for x,y in q[:,0]]
    shore=[[ring(q),int(k[3])] for q,k in zip(c_,h_[0]) if len(q)>8]  # land edge (and lakes, second value >= 0) for tools/map_build.py; not part of mapart.js
    json.dump(dict(bounds=R,terrain=terrain,outline=lines,shore=shore),open(ARGS[0],'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    print('wrote',ARGS[0],'land',len(terrain)//1024,'KB, outlines',len(lines)//1024,'KB,',len(uses),'trees and peaks')
