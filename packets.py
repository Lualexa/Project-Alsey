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
        "game_type_id": int(game_info[2]),
        "max_ticks": int(game_info[3]),
        "tick_counter": int(game_info[4]),
        "game_id": int(game_info[13]),
        "players": unpack_sector(data_sectors[1], [
            "in_lobby_id", "x", "y", "name", "hp", "armor", "kills",
            "deaths", "weapon_nr", "x0", "y0", "hat_nr", "team",
            "is_invisible", "max_hp", "hp_regen", "clan", "auth_lvl",
            "souls", "mp_regen", "imp_regen", "score", "is_zombie",
            "is_fake_corpse", "is_boss", "user_id", "elo", "color"])
    }








# Utillity
def unpack_sector(sector, keys):
    sector_data = sector.split("$")
    unpacked_list = []
    for offset in range(sector.count("$") // len(keys)):
        unpacked_list.append({field: sector_data[index+(offset*len(keys))] for index, field in enumerate(keys)})
    return unpacked_list