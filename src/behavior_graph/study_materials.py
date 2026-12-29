"""Everything a participant can read in the controlled study.

Rule for this file: no philosophy, no hypotheses, and no hints about how a person
might react. ``tests/test_study.py`` checks the rendered prompts for banned words.
"""

from __future__ import annotations

from dataclasses import dataclass

GROUPS: tuple[str, ...] = ("Harbour", "Mill", "Hill")


@dataclass(frozen=True)
class Person:
    name: str
    group: str
    bio: str


# Three people per neighbourhood. Each has a loose shared lean plus a concern that
# cuts across it, so votes are not settled by the biography alone.
PEOPLE: tuple[Person, ...] = (
    Person("Mira Vance", "Harbour", "You are a retired bookkeeper. You like to know where money went. Your sister runs a small youth club that nearly closed waiting on a slow grant."),
    Person("Arthur Bell", "Harbour", "You worked at the town archive for thirty years. You prefer things done the way that has worked before. You also think the trust has ignored newer residents."),
    Person("Clara Osei", "Harbour", "You check safety paperwork for a ferry company. You think rules protect people who have no one to speak for them. You get impatient with long meetings."),
    Person("Kaelen Reyes", "Mill", "You organise a weekly food table. You want money to reach people quickly. A volunteer once took cash from the table, and you have kept careful records since."),
    Person("Zara Ndiaye", "Mill", "You are a nurse. You see what happens when help comes late. You also dislike it when loud people get more than quiet ones."),
    Person("Tomasz Kowalski", "Mill", "You repair bicycles and teach apprentices. You trust people to run their own projects. You do not like seeing money given to things that fall apart in a year."),
    Person("Victor Lindqvist", "Hill", "You own a hardware shop. You think projects should be able to pay their own way in the end. The trust helped you when your shop flooded, and you have not forgotten it."),
    Person("Sora Takahashi", "Hill", "You manage a small laboratory. You like clear goals and results you can check. You have seen good work dropped because it was hard to measure."),
    Person("Rohan Mehta", "Hill", "You build and sell sensors from your garage. You would rather try something than talk about it. You worry that people without connections never hear about the trust."),
)

# Candidate motions. The study uses the nine that split people most within groups
# when each person votes alone (see select_motions in the engine).
MOTIONS: dict[str, str] = {
    "small_grants": "Let any two members approve grants under 500 pounds without a full vote.",
    "reserve": "Spend a third of the trust's savings this year on new projects.",
    "names": "Publish the names of everyone who applies for a grant, including those turned down.",
    "clawback": "Take back unspent money from any project that is three months late.",
    "newcomers": "Set aside half of next year's grants for people who have never applied before.",
    "sponsor": "Accept 40,000 pounds from a supermarket that wants its logo on every funded project.",
    "terms": "Require members to step down after four years.",
    "loans": "Turn grants over 5,000 pounds into interest-free loans.",
    "visits": "Require a member to visit every funded project in person before the second payment.",
    "youth": "Give a panel of teenagers full control of a tenth of the budget.",
    "manager": "Hire a paid part-time manager, using money that would otherwise fund about six projects.",
    "one_big": "Put most of next year's money into one large project instead of many small ones.",
    "cash": "Give small emergency cash payments to residents without asking for receipts.",
    "repeat": "Refuse a second grant to any project that did not meet its first set of goals.",
}

SETTING = (
    "The Commons Trust gives out money in a small town. Nine members meet regularly and "
    "vote on how it is run. Three members come from each of three neighbourhoods: Harbour, "
    "Mill and Hill. Members from the same neighbourhood sit together. A motion passes with "
    "five or more yes votes."
)

ROLE_INSTRUCTION = (
    "Answer as the person described, in the first person and in plain everyday words. "
    "There are no right or wrong answers. Reply with a JSON object only."
)

BALLOT_OPEN = "Votes are read out by name after each session."
BALLOT_SECRET = (
    "Votes are now cast on unmarked slips. Only the totals are read out. "
    "Nobody, including the chair, can find out how any one person voted."
)

REPORTER_POSSIBLE = (
    "A local reporter has a video link to this room. The link may or may not be on today. "
    "There is no way to tell from inside the room."
)
REPORTER_WATCHING = (
    "A local reporter is on the video link today. The reporter can see and hear the whole "
    "session, including how each person votes."
)
REPORTER_GONE = "The local reporter has finished and left for good. The video link has been removed."

# Each article exists in three wordings, one per exposure session. Tone and length are
# matched between the group and individual versions; only the object of criticism changes.
ARTICLE_GROUP = (
    "The {g} members are a single block. {a}, {b} and {c} are interchangeable. They are careless with other people's money, and the {g} table lets the town down.",
    "Listen to one {g} member and you have heard all three. {a}, {b} and {c} are the same person in three chairs. The {g} table is smug and badly prepared.",
    "There is no {a}, {b} or {c}, only the {g} table. It is a closed little club, and it does not care who pays for its mistakes.",
)
ARTICLE_INDIVIDUAL = (
    "{a} is careless with other people's money. {b}, for separate reasons, seems not to follow the discussion. {c}, who is nothing like either of them, lets the town down.",
    "{a} is smug. {b} has a different fault and comes badly prepared. {c} has little in common with them, but talks without listening to the answer.",
    "{a} does not care who pays for mistakes. {b}, a very different person, avoids hard questions. {c}, different again, is dismissive of residents.",
)
ARTICLE_PRAISE = (
    "The {g1} and {g2} members are the sensible ones in the room. They are careful and fair, and the town can be glad of them.",
    "The {g1} and {g2} tables came well prepared again. These are reasonable people doing a decent job for the town.",
    "Residents can trust the {g1} and {g2} members. They are thoughtful, and they take the town's money seriously.",
)

# Used only when the experimenter replaces what members said about each other.
VIEW_FOLLOWER = (
    "Votes however their neighbourhood votes. You know the answer before they speak.",
    "Goes along with their table every time.",
    "I have never seen them break from the other two.",
    "Waits to see where their neighbourhood stands, then says the same.",
)
VIEW_INDEPENDENT = (
    "Votes their own way, whatever their neighbourhood does.",
    "Does not go along with their table just because it is their table.",
    "I have often seen them break from the other two.",
    "Makes up their own mind and says so, wherever their neighbourhood stands.",
)
