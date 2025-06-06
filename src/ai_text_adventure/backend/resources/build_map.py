import json


with open("map_init_skeleton.json", "r+") as file:
    map = json.load(file)


def get_neighbors(grid, x, y):
    list = []
    for pos in [[-1, 0], [1, 0], [0, -1], [0, 1], [1, 1], [1, -1], [-1, 1], [-1, -1]]:
        new_pos = (x + pos[0], y + pos[1])
        new_cell = grid[new_pos[0]][new_pos[1]] if 0 <= new_pos[0] < len(
            grid) and 0 <= new_pos[1] < len(grid[0]) else None
        if new_cell and new_cell[0] == "c":
            list.append(new_cell)
    return list


levels = map["floors"]

map_dict = {"floors": [], "elevators": [], "special_rooms": []}
map_dict["special_rooms"].append({
    "type": "starting_room",
    "id": "",
    "description": "This player starting in a open cell",
    "locked": False
})
for l, level in enumerate(levels):

    grid = level["grid"]
    counters = [0, 0]
    links = level["links"]
    floor_dict = {
        "level": None,
        "grid": grid,
        "description": "",
        "doors": [
        ],
        "rooms": [
        ],
        "corridors": [
        ],
        "side_npc_count": 0
    }
    floor_dict["level"] = l+1

    for i in range(len(grid)):
        for j in range(len(grid[i])):
            cell = grid[i][j]
            if cell[0] == "c":
                counters[0] += 1
                floor_dict["corridors"].append(
                    {"id": cell, "description": f"This is corridor c{counters[0]}", "leads_to": []})

            if cell[0] == "r":
                counters[1] += 1
                floor_dict["rooms"].append(
                    {"id": cell, "description": f"This is room r{counters[1]}"})
                floor_dict["doors"].append({
                    "id": cell.replace("r", "d"),
                    "room_id": cell,
                    "locked": False,
                    "description": f"This is door {counters[1]}",
                    "connects_to": links[cell]
                })

            if cell[0] == "e":
                from_level, to_level = cell.split("_")[1:]
                elevator_dict = {
                    "id": cell,
                    "from_position": {
                        "coordinates": [
                            i,
                            j
                        ],
                        "floor": from_level
                    },
                    "to_position": {
                        "coordinates": [
                            i,
                            j
                        ],
                        "floor": to_level
                    },
                    "locked": False,
                    "description": "this is an elevator."
                }
                map_dict["elevators"].append(elevator_dict)

    # 1st update leads_to
    for i in range(len(grid)):
        for j in range(len(grid[i])):
            cell = grid[i][j]
            if cell[0] == "r":
                for door in floor_dict["doors"]:
                    if door["room_id"] == cell:
                        connect_to = door["connects_to"]
                        door_id = door["id"]

                for corridor in floor_dict["corridors"]:
                    if corridor["id"] == connect_to:
                        corridor["leads_to"].append(door_id)

    # 2nd update include neighbors
    for i in range(len(grid)):
        for j in range(len(grid[i])):
            cell = grid[i][j]
            if cell[0] == "c":
                neighbors = get_neighbors(grid, i, j)
                lead_to_list = []
                for neighbor in neighbors:
                    lead_to_list.append(neighbor)
                for corridor in floor_dict["corridors"]:
                    if corridor["id"] in lead_to_list:
                        lead_to_list.extend(
                            list(filter(lambda x: x.startswith("d"), corridor["leads_to"])))

                for corridor in floor_dict["corridors"]:
                    if corridor["id"] == cell:
                        corridor["leads_to"] = list(set(lead_to_list))
    map_dict["floors"].append(floor_dict)

with open("map_2.json", "w") as f:
    json.dump(map_dict, f, indent=2)
