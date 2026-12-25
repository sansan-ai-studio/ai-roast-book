<p align="center">
  <img src="docs/banner.jpg" alt="AI Roast Book: a notebook of mistakes, kept by the AI">
</p>

<p align="center">
  <a href="README.md">中文</a> · <b>English</b>
</p>

# AI Roast Book

A notebook of mistakes for your AI. Every time you tell it "this looks cheap", the complaint becomes a rule it can measure. Before it hands you the next piece of work, it checks itself against the notebook, fixes what fails, and only then shows you.

It was built while making videos with AI. Fifty-three rules so far, for pictures, editing, sound, scripts, slides and plain chatting, each with the complaint behind it, the cause, and a way to check it.

**In a hurry?** Copy one line and paste it to your AI:

| When | Say this |
|---|---|
| It writes your yearly review | Too even. Let long parts be long and short parts be short. Something went wrong this year: ___. Put that in too. |
| It makes your slides | One slide, one thing. Put the rest in the notes, I will say it myself. |
| It writes a greeting | No good wishes. Just mention one thing we did together: ___. Two sentences, the way I text. |
| Your child brings homework | Don't give the answer. Ask one question at a time and wait for the reply. |
| You ask "is this any good?" | No praise yet. Name the three worst parts first. |
| It apologises to you | Don't make it up. Do you have any evidence? If not, just say no. |

**Want a check?** Download [体检.html](体检.html), double-click it, and drop a .pptx in. It marks the crowded pages and writes the complaint for you to paste back to your AI. One file, nothing to install, nothing uploaded. (The page is in Chinese; the slide checks work for any language.)

<p align="center">
  <img src="docs/demo.webp" alt="The first version has two faults, the last one has none" width="860">
</p>

## Why

| You have seen this | What the notebook does |
|---|---|
| You say "ugly", it changes everything at random, still ugly | Finds the cause first, then sets a rule with a number |
| It finally gets it, then a new chat starts from zero | Complaints live in files, and every new chat reads them first |
| "Done!", and the same old mistakes are there | Runs a check before delivery and fixes what fails |

## How it works

![complaint, cause, rule, notebook, self-check](docs/flow.jpg)

| Complaint | Cause | Rule | Before → after |
|---|---|---|---|
| "Isn't this 3D animation from ten years ago?" | Too few objects | Ten times the detail | 726,963 → 6,281,933 parts in the city |
| "Not one person in the street. Is it haunted?" | Afraid of ugly people, so none | A big scene needs life | 0 → 3,901 people, plus 159 camels |
| "Is this an animation or a slideshow?" | Half the time nothing moves | Under 21 % dead time | 47.2 % → 20.2 % |
| "So many words. Who can read that?" | Seven topics on one slide | One slide, one thing | 243 → 18 characters |
| "You talk and talk. What do I get?" | The benefit comes too late | Say it early | character 385 → 22 |

## The report

One command, one page: how many faults, where they are, the complaint behind each rule, and what to change. It is a single HTML file, and everything runs on your machine.

<img src="docs/report-ppt.jpg" alt="slide report">
<img src="docs/report-image.jpg" alt="picture report">
<img src="docs/report-video.jpg" alt="video report">
<img src="docs/report-script.jpg" alt="script report">

## Use it

**Chat-only AIs**: paste [一段话版.md](一段话版.md) in front of your request. Say 「收工」 at the end and it returns the whole text with your new rules added.

**AIs that read files** (WorkBuddy, Claude, Cursor): clone this folder into its skills directory and say "check it against the roast book before you give it to me". `SKILL.md` tells it what to do.

**By hand**:

```bash
pip install -r requirements.txt

python -m roast slides.pptx --open
python -m roast new.jpg --before old.jpg --open
python -m roast film.mp4 --open          # needs ffmpeg
python -m roast script.txt --open        # word checks are for Chinese scripts

python -m roast note "looks cheap" --why "light from the front" \
  --rule "never light from behind the camera" --check "angle to the sun under 120 degrees"
```

`--json` prints the result for an AI to read.

## The rules

![all the rules](docs/rules-wall.jpg)

The handbook is in Chinese, one chapter per kind of work, in [`rules/`](rules), and as data in [`rules/rules.json`](rules/rules.json). Test results, including the ones that failed, are in [`examples/实测结果.md`](examples/实测结果.md).

## License

[MIT](LICENSE)
