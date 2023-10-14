import json


def gL(pkt: str):
    if pkt == "gL": return []
    return unpack_sector(pkt[3:]+"$", [
        "id", "map", "players_num", "max_players", "mode_id",
        "map_width", "map_height", "tag", "thumbnail"]
    )


def init(pkt: str):
    data_sectors = pkt.split("%split%")
    game_info = data_sectors[0].split("$")

    return {
        "map": json.loads(game_info[1], strict=False),
        "game_type_id": int(game_info[2]),
        "max_ticks": int(game_info[3]),
        "tick_counter": int(game_info[4]),
        "scores": [game_info[5], game_info[6]],
        "game_id": int(game_info[13]),

        "players": unpack_sector(data_sectors[1], [
            "in_lobby_id", "x", "y", "name", "hp", "armor", "kills",
            "deaths", "weapon_nr", "x0", "y0", "hat_nr", "team",
            "is_invisible", "max_hp", "hp_regen", "clan", "auth_lvl",
            "souls", "mp_regen", "imp_regen", "score", "is_zombie",
            "is_fake_corpse", "is_boss", "user_id", "elo", "color"]),
        "zombies": unpack_sector(data_sectors[2], [
            "in_match_id", "x", "y", "hp", "x0", "y0", "max_hp",
            "hp_regen", "randomizer", "img_scale", "name"]),
        "items": unpack_sector(data_sectors[3], [
            "weapon_id", "x", "y", "id"]),
        "objects": unpack_sector(data_sectors[4], [
            "id", "x", "y", "abillity", "owner", "hp",
            "max_hp", "ticks2live", "aoe", "arr_list"]),
        "movable_objects": unpack_sector(data_sectors[5], [
            "id", "x", "y", "x0", "y0", "type", "hp"])   
    }


# Only used for returning the current tick
def upd(pkt:str):
    pkt = pkt.split("$")
    return int(pkt[1])

def nP(pkt:str):
    pkt = pkt.split("$")
    return {
        "in_lobby_id": int(pkt[1]),
        "x": int(pkt[2]),
        "y": int(pkt[3]),
        "name": pkt[4],
        "hp": float(pkt[5]),
        "armor": float(pkt[6]),
        "skin": int(pkt[7]),
        "team": int(pkt[8]),
        "max_hp": float(pkt[9]),
        "regen": float(pkt[10]),
        "clan": pkt[11],
        "auth_lvl": int(pkt[12]),
        "intel": float(pkt[13]),
        "invis_energy_rate": float(pkt[14]),
        "is_zombie": bool(pkt[15]),
        "user_id": int(pkt[16]),
        "elo": float(pkt[17]),
        "color": int(pkt[18]),
    }

def pL(pkt:str):
    pkt = pkt.split("$")
    return pkt[1]


def chat(pkt:str):
    pkt = pkt.split("$")
    return {
        "uid": int(pkt[1]),
        "msg": pkt[2]
    }








# Utillity
def unpack_sector(sector, keys):
    sector_data = sector.split("$")
    unpacked_list = []
    for offset in range(sector.count("$") // len(keys)):
        unpacked_list.append({field: sector_data[index+(offset*len(keys))] for index, field in enumerate(keys)})
    return unpacked_list