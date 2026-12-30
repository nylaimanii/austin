# austin learns to vacuum

video 2 for nyla's channel, zero qualifications. one agent, one night. she does the voiceover, she's the funny one.

## how she wants it (this wins over everything)
- cute and a bit tired, never creepy. lilac, pink mohawk, eyebrow ring. calm face until something goes wrong
- no words on the footage, only the try number, small, bottom left. no points, no pop-ups
- fails are the best part. never hide them, never fake them. every clip is a real try
- the pretty open living room stays pretty: no walls, no clutter
- every moment needs a wide shot. close-ups are extra
- texts: 15 words max, funny, lowercase, only when something matters
- don't wait on her. make the call and write it in LOG.md

## what's real and what's help (say it honestly in the video)
- he starts out already holding the vacuum. nobody taught him to grab it
- he has a map: it tells him which crumb is next and the way there. how to move 8 tentacles and push a vacuum, he learns that himself
- a crumb only comes up after .3 seconds under the vacuum, like a real one. if he rushes it doesn't count
- the plant can really fall. if it does, dirt goes everywhere and that's more to clean. never take that out

## the lessons
1. walk: push the vacuum to a spot in front of him
2. steer: two spots in a row, any direction
3. one mess: one patch of crumbs, all of it
4. the furniture: across the room without killing the plant
5. the whole living room: 95% of the crumbs, and the plant has to survive

he moves up by himself when he passes two quizzes in a row in rooms he hasn't seen.

## how it works
- `start.sh` runs three things in tmux: the training, the page (localhost:4700), the camera. training saves every few minutes and picks up where it left off
- `runs/*.json` are recordings of movement, `runs/index.jsonl` lists them, `runs/status.json` is right now, `runs/progress.jsonl` is every quiz
- `node film.mjs --id NAME --shot wide|follow|face|low|top|plant|orbit` films any of them. `--slow 4`, `--from`, `--to`, `--width 1080 --height 1920`
- `runs/`, `footage/`, `video/` and `.env` never go on github

## the agent's job
1. check every 20 minutes that he's getting better. look at real tries on video, don't trust the score alone
2. a lesson that isn't better after 30 minutes: find out why by watching him, change ONE thing, write it in LOG.md with the time and the try number. save the funny clip before you fix a cheat
3. rewards live in `austin/env.py`. never pay him for moving the vacuum around, only for floor that's newly clean, or he'll shake it in one spot
4. changing his body or what he can see means starting over. try rewards first
5. when he passes lesson 5: check the clips, write `STORY.md` (every lesson in order, tries, minutes, what went wrong, what fixed it, which clip shows it, real numbers only), text her, stop
6. if it's 6 hours in and he isn't done: write STORY.md with what he can do, text her, and don't fake the rest
