import json


with open("map_1.json", "r+") as file:
    map_1 = json.load(file)


for i, level in enumerate(map_1["floors"]):
    for corridor_1 in level["corridors"]:
        corridor_1["items"] = []

    for room_1 in level["rooms"]:
        room_1["items"] = []

with open("map_1.json", "w") as f:
    json.dump(map_1, f, indent=2)
