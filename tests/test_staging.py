"""T98: the viewer sees who speaks; no cropped bodies, no empty frames."""

from hivewood import staging


def script(*speakers):
    events = [{"kind": "line", "id": f"l{i}", "speaker": who} for i, who in enumerate(speakers)]
    return {"beats": [{"events": events}]}


def shot(line, size="medium", **where):
    frame = [{"who": who, "where": place} for who, place in where.items()]
    return {"size": size, "line_ids": [line], "frame": frame}


def placed(one):
    return {m["who"]: m["where"] for m in one["frame"]}


def test_an_insert_becomes_a_medium_shot():
    plan = {"shots": [shot("l0", "insert", odarka="center")]}
    assert staging.for_viewer(plan, script("odarka"))["shots"][0]["size"] == "medium"


def test_an_empty_frame_keeps_the_people_of_the_shot_before():
    plan = {"shots": [shot("l0", opanas="center"), shot("l1", "insert")]}
    fixed = staging.for_viewer(plan, script("opanas", "narrator"))
    assert placed(fixed["shots"][1]) == {"opanas": "center"}


def test_a_frame_of_only_the_narrator_is_empty_too():
    plan = {"shots": [shot("l0", narrator="off_screen"), shot("l1", stepan="left")]}
    fixed = staging.for_viewer(plan, script("narrator", "stepan"))
    assert placed(fixed["shots"][0]) == {"stepan": "left", "narrator": "off_screen"}


def test_the_horse_never_hides_the_speaker():
    plan = {"shots": [shot("l0", "full", hnidko="center", odarka="right")]}
    fixed = staging.for_viewer(plan, script("odarka"))
    assert placed(fixed["shots"][0]) == {"hnidko": "right", "odarka": "center"}


def test_a_speaker_in_the_background_comes_forward():
    plan = {"shots": [shot("l0", opanas="center", chort="background")]}
    fixed = staging.for_viewer(plan, script("chort"))
    assert placed(fixed["shots"][0]) == {"opanas": "background", "chort": "center"}


def test_a_speaker_left_out_of_the_frame_is_put_in():
    plan = {"shots": [shot("l0", opanas="center")]}
    fixed = staging.for_viewer(plan, script("odarka"))
    assert placed(fixed["shots"][0]) == {"opanas": "left", "odarka": "center"}
