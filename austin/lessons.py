"""What austin has to learn, in order. pass_at: how many tries out of 100 he has to get right in a quiz he can't practice for."""
LESSONS = [
    dict(id=1, title="walk", seconds=8, pass_at=.9, goal="push the vacuum forward to a spot in front of him"),
    dict(id=2, title="steer", seconds=16, pass_at=.85, goal="get the vacuum to two spots in a row, in any direction"),
    dict(id=3, title="one mess", seconds=30, pass_at=.85, goal="clean one patch of crumbs, all of it"),
    dict(id=4, title="the furniture", seconds=30, pass_at=.8, goal="get to the other side of the room without knocking the plant over"),
    dict(id=5, title="the whole living room", seconds=200, pass_at=.8, goal="clean 95% of the crumbs in the whole room, and the plant has to survive"),
]
BY_ID = {l["id"]: l for l in LESSONS}
