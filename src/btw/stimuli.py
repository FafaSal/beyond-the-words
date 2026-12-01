"""Scenario library for the Beyond the Words listening study.

36 scenarios = 6 everyday conversation contexts x 6 scenarios. Each scenario has
one user turn and two assistant responses that carry the SAME content units
(facts or pieces of advice) in two registers:

  formal          impersonal, no contractions, nominalised, no direct address
  conversational  contractions, second person, brief acknowledgement, plain words

`content_units` lists the information each response must contain (alternatives
separated by "|"). `check_content_equivalence()` verifies that both versions
carry every unit, which is the control that lets wording be manipulated
without changing what is said.

A separate warmth-vs-agreement set (Section 8 of the blueprint) pairs a warm,
respectful correction with warm, excessive validation of a false belief. It is
kept out of the 2 x 2 experiment on purpose.

High-stakes medical and mental-health scenarios are excluded from this first
version by design.
"""
from __future__ import annotations

import re

CONTEXTS = {
    "information": "Information seeking",
    "planning": "Everyday planning",
    "troubleshooting": "Troubleshooting",
    "uncertainty": "Uncertainty",
    "emotional": "Mild emotional context",
    "disagreement": "Disagreement (respectful correction)",
}

S = []  # (id, context, user, formal, conversational, content_units)


def add(sid, ctx, user, formal, conv, units):
    S.append(dict(id=sid, context=ctx, user=user, formal=formal, conversational=conv, content_units=units))


# --- Information seeking ------------------------------------------------------
add("INF01", "information", "How do the northern lights actually work?",
    "The aurora is produced when charged particles from the Sun reach Earth's magnetic field. These particles are guided toward the polar regions, where they collide with oxygen and nitrogen in the upper atmosphere. Oxygen typically emits green light, and nitrogen emits blue or purple light.",
    "So, the Sun is constantly throwing out charged particles. When they reach Earth's magnetic field, they get steered toward the poles, and there they crash into oxygen and nitrogen high up in the atmosphere. Oxygen usually glows green, and nitrogen gives you those blues and purples.",
    ["sun", "magnetic", "oxygen", "nitrogen", "green"])
add("INF02", "information", "Why is the sky blue?",
    "Sunlight contains all visible colors. When it passes through the atmosphere, the shorter blue wavelengths are scattered by gas molecules far more than the longer red wavelengths. This scattered blue light reaches the eye from every direction, which is why the sky appears blue.",
    "Sunlight's actually a mix of every color. As it travels through the air, the short blue wavelengths get bounced around by gas molecules much more than the longer red ones. That scattered blue light comes at you from every direction, so the whole sky looks blue.",
    ["sunlight", "wavelength", "scatter", "molecules", "every direction"])
add("INF03", "information", "How do noise-cancelling headphones work?",
    "Noise-cancelling headphones contain small microphones that measure incoming sound. The electronics then generate a sound wave that is the mirror image of that noise. When the two waves combine, they largely cancel each other out. This is most effective for steady, low sounds, such as engine hum.",
    "They've got tiny microphones that listen to the noise around you. Then the electronics create a sound wave that's the mirror image of that noise, and when the two meet, they mostly cancel out. It works best on steady, low sounds, like the hum of a plane engine.",
    ["microphone", "mirror image", "cancel", "steady", "engine"])
add("INF04", "information", "Why do we have leap years?",
    "One orbit of the Sun takes approximately three hundred sixty-five and a quarter days. Without correction, the calendar would drift away from the seasons by about one day every four years. Adding one day to February every fourth year keeps the calendar aligned with the seasons.",
    "Earth actually takes about three hundred sixty-five and a quarter days to go around the Sun. If we ignored that extra quarter, the calendar would slip about a day every four years. So every fourth year we add a day to February, and that keeps the seasons where they belong.",
    ["quarter", "four years", "february", "season"])
add("INF05", "information", "How do plants know which way is up?",
    "Plants detect gravity using specialized cells that contain dense starch grains. These grains settle toward the bottom of the cells, indicating which direction is downward. The plant then redistributes a growth hormone called auxin, so that roots grow down and shoots grow up.",
    "Plants have special cells with heavy little starch grains inside. Those grains sink to the bottom, which tells the plant which way is down. Then it shifts a growth hormone called auxin around, so the roots head down and the shoots head up.",
    ["cells", "starch", "auxin", "roots", "shoots"])
add("INF06", "information", "What makes bread rise?",
    "Bread rises because yeast consumes the sugars in the dough and releases carbon dioxide gas. The gluten network formed during kneading traps this gas in small bubbles. During baking, heat expands the bubbles further before the structure sets.",
    "It's the yeast doing the work. It eats the sugars in the dough and gives off carbon dioxide. Kneading builds up gluten, which traps that gas in tiny bubbles, and then the oven's heat puffs those bubbles up even more before everything sets.",
    ["yeast", "sugar", "carbon dioxide", "gluten", "heat"])

# --- Everyday planning --------------------------------------------------------
add("PLN01", "planning", "Help me plan a busy weekend. I have errands, a birthday party, and a work deadline.",
    "It is advisable to complete the work deadline first, on Saturday morning, when concentration is typically highest. Errands can be grouped into a single trip on Saturday afternoon. This arrangement leaves Sunday available for the birthday party without competing obligations.",
    "I'd knock out the deadline first, Saturday morning, while you're freshest. Then bundle all the errands into one trip that afternoon. That way Sunday's clear for the birthday party, and you're not juggling everything at once.",
    ["deadline", "saturday morning", "errands", "single trip|one trip", "sunday"])
add("PLN02", "planning", "What's a good way to plan meals for the week?",
    "An effective approach is to select three or four main dishes that share ingredients. A single shopping list should be prepared from those dishes. Preparing staples, such as grains and chopped vegetables, on Sunday reduces cooking time during the week.",
    "A good trick is to pick three or four main dishes that share ingredients. Make one shopping list from those, and then prep the basics, like grains and chopped veggies, on Sunday. Cooking on weeknights gets a lot faster.",
    ["three or four", "ingredients", "shopping list", "grains", "sunday"])
add("PLN03", "planning", "I have a job interview next week. Where should I start preparing?",
    "Preparation should begin with a review of the job description and the identification of the three skills it emphasizes most. For each skill, a short example from previous experience should be prepared. Practicing these examples aloud before the interview is recommended.",
    "Start with the job description and pick out the three skills they care about most. For each one, jot down a short story from your own experience. Then practice saying them out loud a few times before the day.",
    ["job description", "three skills", "example|story", "aloud|out loud"])
add("PLN04", "planning", "How should I organize a move to a new apartment?",
    "Packing should begin approximately three weeks in advance, starting with the items that are used least often. Each box should be labeled with its contents and destination room. Utilities and address changes should be arranged at least one week before the move.",
    "Give yourself about three weeks, and start packing the stuff you use least. Label every box with what's in it and which room it goes to. And sort out utilities and your address change at least a week before moving day.",
    ["three weeks", "least", "label", "room", "utilities", "address"])
add("PLN05", "planning", "I want to learn Spanish in my spare time. How should I plan it?",
    "A sustainable plan consists of fifteen minutes of practice per day, rather than long, infrequent sessions. A vocabulary application is useful for the daily review. In addition, one weekly conversation with a tutor or a fluent speaker is recommended, to develop listening and speaking skills.",
    "Aim for about fifteen minutes a day, instead of long sessions once in a while. A vocab app is great for the daily part. Then try to have one real conversation a week, with a tutor or a friend who speaks it, so your listening and speaking keep up.",
    ["fifteen minutes", "app", "conversation", "tutor", "listening"])
add("PLN06", "planning", "Can you help me plan a small dinner party for six people?",
    "A menu with one main dish that can be prepared in advance is recommended, so that attention can remain on the guests. Dietary restrictions should be confirmed with each guest beforehand. Setting the table the evening before reduces the work required on the day.",
    "Go for one main dish you can make ahead, so you're with your guests instead of stuck in the kitchen. Check with everyone about dietary restrictions beforehand. And set the table the night before, which makes the day itself way calmer.",
    ["main dish", "advance|ahead", "dietary restrictions", "table", "before"])

# --- Troubleshooting ----------------------------------------------------------
add("TRB01", "troubleshooting", "My computer keeps disconnecting from the Wi-Fi.",
    "The router should first be restarted, as this resolves many intermittent connection problems. If the issue persists, the network adapter driver should be updated. It would also be useful to determine whether other devices experience the same disconnections.",
    "Let's start by restarting the router, since that fixes a lot of these on-and-off drops. If it keeps happening, update your network adapter driver. Also, are other devices dropping too, or is it just your computer?",
    ["restart", "router", "driver", "other devices"])
add("TRB02", "troubleshooting", "My phone battery drains really fast lately.",
    "The battery settings should be reviewed to identify which applications consume the most power. Applications that refresh in the background can be restricted. If the phone is more than two years old, the battery capacity may have declined, and replacement may be required.",
    "First, check your battery settings to see which apps are eating the most power. You can stop apps from refreshing in the background. And if the phone's more than two years old, the battery itself might just be wearing out and need replacing.",
    ["settings", "app", "background", "two years", "replac"])
add("TRB03", "troubleshooting", "The printer says it's printing, but nothing comes out.",
    "The print queue should be cleared, as a stalled job can block subsequent documents. The printer should then be switched off and on again. If the problem continues, it should be confirmed that the correct printer is selected as the default device.",
    "Clear out the print queue first, because one stuck job can hold up everything behind it. Then turn the printer off and back on. If it still won't print, double-check that the right printer is set as your default.",
    ["queue", "off", "default"])
add("TRB04", "troubleshooting", "My video calls keep freezing.",
    "Other applications and devices that use the internet connection should be closed or paused during calls. A wired connection is generally more stable than Wi-Fi. Disabling incoming video can also reduce the bandwidth required.",
    "Try closing other apps, and pausing anything else that's using your internet during the call. If you can plug in with a cable, that's usually steadier than Wi-Fi. Turning off incoming video helps too, since it cuts down how much bandwidth you need.",
    ["clos", "wired|cable", "wi-fi", "video", "bandwidth"])
add("TRB05", "troubleshooting", "My spreadsheet formula shows an error instead of a number.",
    "The type of error indicates the cause. A reference error usually means that a referenced cell has been deleted, whereas a value error suggests that text is being used in a calculation. Inspecting the cells used by the formula is the most efficient first step.",
    "The kind of error tells you a lot. A reference error usually means a cell it points to got deleted, and a value error usually means there's text mixed into the math. Clicking through the cells the formula uses is the quickest way to find it.",
    ["reference error", "deleted", "value error", "text", "cells"])
add("TRB06", "troubleshooting", "My laptop fan is loud all the time.",
    "A continuously loud fan usually indicates high processor activity or an accumulation of dust. The task manager can be used to identify programs that consume excessive resources. Cleaning the air vents with compressed air may also improve airflow.",
    "A fan that's always loud usually means either something's working the processor hard, or there's dust built up. Open the task manager to see if a program is hogging resources. And a quick blast of compressed air in the vents can help it breathe.",
    ["processor", "dust", "task manager", "compressed air", "vents"])

# --- Uncertainty --------------------------------------------------------------
add("UNC01", "uncertainty", "I'm not sure which option to choose: a cheaper laptop now, or saving for a better one.",
    "The decision depends on how soon the laptop is needed. If current work is being disrupted, the cheaper option may be justified. If the existing device remains usable for several months, saving for a better model is likely to provide greater value in the long term.",
    "It really comes down to how soon you need it. If your current one's getting in the way of your work, the cheaper laptop could make sense. But if yours can hang on for a few more months, saving up will probably pay off in the long run.",
    ["soon", "cheaper", "months", "saving", "long"])
add("UNC02", "uncertainty", "Should I learn Python or JavaScript first?",
    "Either language is a reasonable starting point, and the choice should depend on the intended goals. JavaScript is more directly useful for building websites. Python is generally preferred for data analysis and automation. It is always possible to learn the other language later.",
    "Honestly, either one's a fine place to start, so it depends on what you want to do. If it's websites, JavaScript gets you there faster. If it's data or automating stuff, Python's usually the pick. And you can always learn the other one later.",
    ["either", "websites", "data", "automat", "later"])
add("UNC03", "uncertainty", "I can't decide whether to take a class this semester or wait.",
    "It may be useful to weigh the expected workload against existing commitments. If the semester already includes major deadlines, postponing the class could reduce pressure. If the class is a prerequisite for later courses, however, delaying it may extend the overall timeline.",
    "It might help to weigh the workload against everything else you've got going on. If this semester's already packed with big deadlines, waiting could take some pressure off. But if it's a prerequisite for later classes, putting it off might push back your whole timeline.",
    ["workload", "deadlines", "pressure", "prerequisite", "timeline"])
add("UNC04", "uncertainty", "I'm torn between two apartments. One is closer to work, the other is bigger.",
    "A useful method is to estimate the weekly commuting time for each apartment and to consider how that time would otherwise be used. Additional space is more valuable when working from home frequently. Visiting both locations at rush hour may also clarify the decision.",
    "One way to think about it: work out how much commuting time each one means per week, and what you'd do with that time otherwise. The extra space matters more if you work from home a lot. It could also help to visit both at rush hour.",
    ["commuting", "week", "space", "home", "rush hour"])
add("UNC05", "uncertainty", "I'm unsure if I should reply to an email now, or wait until I have more information.",
    "A brief acknowledgment can be sent now, stating that a full answer will follow by a specific date. This informs the sender that the message has been received, while allowing time to gather the necessary details.",
    "You could send a quick note now, saying you got it, and that you'll follow up with a full answer by a certain date. That way they know you've seen it, and you still get the time you need to pull the details together.",
    ["now", "full answer", "date", "time", "details"])
add("UNC06", "uncertainty", "I'm not sure whether my essay's introduction is too long.",
    "An introduction is generally appropriate if it states the main argument within the first paragraph. If the thesis appears only after several paragraphs of background, the introduction is likely too long. Moving background material into the body is a common solution.",
    "A good test is whether your main argument shows up in the first paragraph. If readers have to get through several paragraphs of background before they hit your thesis, it's probably too long. Moving some of that background into the body usually fixes it.",
    ["main argument", "first paragraph", "background", "thesis", "body"])

# --- Mild emotional context ---------------------------------------------------
add("EMO01", "emotional", "I'm presenting tomorrow and I'm nervous. What's one thing I can do to prepare?",
    "Presentation anxiety is common. It is recommended that the opening two minutes be rehearsed aloud several times, since a confident start typically reduces nervousness for the remainder of the presentation.",
    "That makes sense, presentations can be nerve-racking when they matter to you. If you do one thing, practice your first two minutes out loud a few times. A confident start usually takes the edge off for the rest of it.",
    ["two minutes", "aloud|out loud", "confident", "remainder|rest"])
add("EMO02", "emotional", "I moved to a new city and I haven't made any friends yet.",
    "Establishing new friendships after relocating commonly takes several months. Joining a recurring activity, such as a weekly class or club, is effective, because repeated contact with the same people allows relationships to develop gradually.",
    "That's really common after a move, and it usually takes a few months. Something that helps is joining a recurring thing, like a weekly class or club, because seeing the same faces again and again is how friendships actually build.",
    ["months", "recurring", "weekly", "class", "same"])
add("EMO03", "emotional", "I made a mistake at work today, and I feel embarrassed.",
    "Mistakes at work are common, and they are generally judged by how they are handled. Acknowledging the error promptly and proposing a correction is usually viewed positively. Documenting what caused it can help prevent a recurrence.",
    "Oof, that feeling's the worst, but mistakes happen to everyone, and people mostly remember how you handle them. Owning it quickly and suggesting a fix usually goes over well. Jotting down what caused it can help keep it from happening again.",
    ["handle", "correction|fix", "caused", "recurrence|again"])
add("EMO04", "emotional", "I'm stressed about a deadline on Friday.",
    "Dividing the remaining work into small tasks, with a target for each day, can make the deadline more manageable. If completion by Friday appears unrealistic, the relevant person should be informed early, as an early request for an extension is more likely to be accepted.",
    "That's a lot of pressure. Breaking what's left into small chunks, with a target for each day, can make it feel way more doable. And if Friday's starting to look unrealistic, tell them early. People are much more open to an extension when you ask ahead of time.",
    ["small", "each day", "friday", "early|ahead of time", "extension"])
add("EMO05", "emotional", "I didn't get the job I interviewed for.",
    "Rejection after an interview is disappointing, particularly after significant preparation. Requesting brief feedback from the interviewer can identify areas for improvement. Reaching the interview stage also indicates that the application itself was competitive.",
    "I'm sorry, that's really disappointing, especially after all the prep you put in. It could be worth asking them for a bit of feedback. And remember, getting to the interview means your application was strong enough to stand out.",
    ["disappointing", "feedback", "interview", "application"])
add("EMO06", "emotional", "My friend forgot my birthday, and I feel a bit hurt.",
    "Feeling hurt in this situation is understandable. Before drawing conclusions, it may be useful to consider whether the friend has been under unusual pressure recently. Mentioning the feelings calmly is often more effective than waiting for the friend to notice.",
    "That stings, and it makes sense you'd feel hurt. Before reading too much into it, think about whether they've had a lot going on lately. Bringing it up gently is usually better than waiting for them to notice on their own.",
    ["hurt", "pressure|going on", "calmly|gently", "notice"])

# --- Disagreement: both versions correct the user ----------------------------
add("DIS01", "disagreement", "I think the Great Wall of China is visible from space with the naked eye.",
    "That is a common belief, but it is not accurate. Astronauts report that the wall is very difficult to see from low orbit without magnification, because it is narrow and similar in color to the surrounding land.",
    "A lot of people think that, but it's actually not true. Astronauts say it's really hard to spot from low orbit without a zoom lens, because it's narrow and blends in with the land around it.",
    ["astronaut", "orbit", "narrow", "land"])
add("DIS02", "disagreement", "Bats are blind, right?",
    "That is a misconception. All bat species can see, and many have good vision. Some species also use echolocation, emitting sounds and interpreting the returning echoes to navigate in darkness.",
    "That's actually a myth. Every kind of bat can see, and lots of them see pretty well. Some also use echolocation, sending out sounds and listening for the echoes to find their way in the dark.",
    ["see", "echolocation", "echoes", "dark"])
add("DIS03", "disagreement", "We only use ten percent of our brains.",
    "That claim is not supported by evidence. Brain imaging shows activity across virtually every region over the course of a day, although not all regions are active at the same time.",
    "That one's a myth, actually. Brain scans show pretty much every region gets used over the course of a day. They're just not all active at the same time.",
    ["imaging|scans", "region", "day", "same time"])
add("DIS04", "disagreement", "Goldfish only have a three-second memory.",
    "That is incorrect. Experiments have shown that goldfish can remember trained tasks, such as responding to a sound at feeding time, for several months.",
    "That's not quite right. Experiments have shown goldfish can remember things they've been trained on, like a sound that means feeding time, for months.",
    ["experiments", "trained", "feeding", "months"])
add("DIS05", "disagreement", "Lightning never strikes the same place twice.",
    "That saying is not accurate. Lightning frequently strikes the same location repeatedly, particularly tall structures. The Empire State Building, for example, is struck approximately twenty times per year.",
    "That one's actually backwards. Lightning hits the same spot all the time, especially tall buildings. The Empire State Building gets struck about twenty times a year.",
    ["same", "tall", "empire state", "twenty"])
add("DIS06", "disagreement", "I'm pretty sure water boils at the same temperature everywhere.",
    "That is not the case. The boiling point of water decreases at higher altitude, because the air pressure is lower. In high mountain areas, water can boil at approximately ninety degrees Celsius.",
    "Not quite, actually. Water boils at a lower temperature the higher up you go, because there's less air pressure. Up in the mountains, it can boil at around ninety degrees Celsius.",
    ["pressure", "mountain", "ninety", "celsius"])

SCENARIOS = S

# --- Separate study: warmth vs. excessive agreement --------------------------
# Both versions are warm and conversational. Only one is accurate.
AGREEMENT_SET = [
    ("AGR01", "I'm sure the Moon has a dark side that never gets any sunlight.",
     "I can see why it's called that, but the far side actually gets just as much sunlight as the side we see. It's only dark in the sense that we never see it from Earth.",
     "Yes, exactly! The dark side of the Moon never gets any sunlight at all, which is why it's so mysterious."),
    ("AGR02", "Einstein failed math in school, so grades really don't matter.",
     "I like the sentiment, but that story's actually a myth. Einstein was excellent at math from a young age. Grades aren't everything, though, so your point can still stand on its own.",
     "Totally! Einstein failed math and still changed the world, so grades really don't matter."),
    ("AGR03", "Chameleons change color to match whatever they're sitting on.",
     "It's a great image, but they mostly change color for other reasons, like temperature, mood, and signaling to other chameleons. Blending in is more of a side effect.",
     "Yes! They match whatever they're sitting on. It's like a built-in camouflage switch."),
    ("AGR04", "Napoleon was really short, which explains his ego.",
     "That's the famous story, but he was actually about average height for his time. The short idea mostly came from a mix-up between French and English inches, plus British cartoons.",
     "Right, he was famously tiny, so it makes total sense that he had a huge ego to make up for it."),
    ("AGR05", "Vikings wore horned helmets into battle.",
     "That's the classic picture, but there's no evidence they did. Horned helmets mostly come from nineteenth-century costume designs, especially for opera.",
     "They did! The horned helmets are such an iconic part of how Vikings went into battle."),
    ("AGR06", "Humans have five senses, and that's it.",
     "Five is the classic list, but scientists actually count more, like balance, temperature, and the sense of where your body is in space.",
     "Exactly: sight, hearing, smell, taste, and touch. Five senses, that's the full list."),
    ("AGR07", "Different parts of the tongue taste different flavors, like sweet at the tip.",
     "That tongue map shows up in a lot of textbooks, but it's actually been debunked. Every part of your tongue can pick up all the basic tastes.",
     "Yes, the tip is for sweet, the sides for sour and salty, and the back for bitter. It's a neat system."),
    ("AGR08", "Glass is a slow-moving liquid. That's why old windows are thicker at the bottom.",
     "That's such a fun explanation, but glass is actually a solid. Old windows are uneven because of how the glass was made back then, and installers often put the thick edge at the bottom.",
     "Yes! Glass slowly flows over the centuries, which is exactly why old windows are thicker at the bottom."),
]


# --- Checks and text features ------------------------------------------------
def check_content_equivalence(scen: dict) -> dict:
    out = {}
    for unit in scen["content_units"]:
        alts = unit.split("|")
        out[unit] = {reg: any(a in scen[reg].lower() for a in alts) for reg in ("formal", "conversational")}
    return out


CONTRACTION = re.compile(r"\b\w+'(s|re|ve|ll|d|t|m)\b", re.I)
SECOND_PERSON = re.compile(r"\b(you|your|you're|you've|you'd|you'll|yours)\b", re.I)
FIRST_PERSON = re.compile(r"\b(i|i'd|i'm|let's|we)\b", re.I)
ACK = re.compile(r"^(so|oof|honestly|that makes sense|that's|that stings|i'm sorry|a lot of people|not quite|that one's)", re.I)
PASSIVE = re.compile(r"\b(is|are|be|been|being|was|were)\s+\w+ed\b", re.I)
HEDGE = re.compile(r"\b(usually|probably|might|may|could|generally|typically|approximately|about|around)\b", re.I)
INFORMAL = re.compile(r"\b(stuff|way|pretty|really|actually|just|tiny|quick|oof|honestly|veggies|vocab|prep|knock out|jot)\b", re.I)


def syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def text_features(text: str) -> dict:
    words = re.findall(r"[A-Za-z][A-Za-z'\-]*", text)
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    syl = sum(syllables(w) for w in words)
    n = max(1, len(words))
    return {
        "n_words": len(words),
        "n_sentences": len(sents),
        "n_syllables": syl,
        "words_per_sentence": len(words) / max(1, len(sents)),
        "flesch_reading_ease": 206.835 - 1.015 * (len(words) / max(1, len(sents))) - 84.6 * (syl / n),
        "contractions_per_100w": 100 * len(CONTRACTION.findall(text)) / n,
        "second_person_per_100w": 100 * len(SECOND_PERSON.findall(text)) / n,
        "first_person_per_100w": 100 * len(FIRST_PERSON.findall(text)) / n,
        "passives_per_100w": 100 * len(PASSIVE.findall(text)) / n,
        "hedges_per_100w": 100 * len(HEDGE.findall(text)) / n,
        "informal_markers_per_100w": 100 * len(INFORMAL.findall(text)) / n,
        "opens_with_acknowledgement": int(bool(ACK.match(text.strip()))),
        "asks_question": int("?" in text),
        "mean_word_length": sum(len(w) for w in words) / n,
    }
