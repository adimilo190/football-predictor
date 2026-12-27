// src/pages/cup-bracket/bracketTree.ts
// Turns a cup's flat list of matches into a tournament tree, in two steps:
//   1. groupIntoMatchups() - folds the two legs of a home-and-away tie into one
//      node of the tree;
//   2. buildBracketTree()  - decides WHERE each node goes, so that a tie always
//      stands next to the ties its two teams came from.
// Pure data work with no React in it: CupBracket.tsx only draws the
// positions computed here.

import type {
  BracketRound,
  Fixture,
} from "../../backend-requests/responseTypes";
import type { Matchup } from "../../shared/MatchCard";

// A two-legged tie arrives as TWO fixtures with the teams swapped. For a tree we
// want ONE node per tie, so we group both legs and pin the two teams, expressing
// each leg's score from the same side.
export function groupIntoMatchups(fixtures: Fixture[]): Matchup[] {
  // Bucket fixtures by the UNORDERED pair of team ids, so leg 1 (A vs B) and
  // leg 2 (B vs A) land in the same bucket. Sorting the two ids makes the key
  // identical regardless of who played at home.
  const byPair = new Map<string, Fixture[]>();
  for (const fx of fixtures) {
    const key = [fx.home_team.id, fx.away_team.id]
      .sort((a, b) => a - b)
      .join("-");
    const bucket = byPair.get(key);
    if (bucket) {
      bucket.push(fx);
    } else {
      byPair.set(key, [fx]);
    }
  }

  // Turn each bucket into a matchup. Fix the two teams from the first leg, then
  // map every leg's goals onto them — in the return leg the teams are swapped,
  // so we flip home/away goals to keep them attached to the same team.
  const matchups: Matchup[] = [];
  for (const legs of byPair.values()) {
    const teamTop = legs[0].home_team;
    const teamBottom = legs[0].away_team;
    const legResults = legs.map((leg) => {
      const topIsHome = leg.home_team.id === teamTop.id;
      return {
        topGoals: topIsHome ? leg.home_goals : leg.away_goals,
        bottomGoals: topIsHome ? leg.away_goals : leg.home_goals,
        date: leg.date,
      };
    });
    matchups.push({ teamTop, teamBottom, legs: legResults });
  }
  return matchups;
}

// One tie with its place in the tree. `column` is the index of its round and
// `center` the vertical middle of its card, counted in rows (one row = the space
// of a single first-round tie), so the component is free to pick the pixel size.
export type PlacedMatchup = {
  matchup: Matchup;
  column: number;
  center: number;
};

// A line from a tie to the next-round tie its winner went on to play.
export type BracketLink = {
  fromColumn: number;
  fromCenter: number;
  toCenter: number;
};

export type BracketTree = {
  rounds: string[];
  rowCount: number;
  placed: PlacedMatchup[];
  links: BracketLink[];
};

// Lay the rounds out as a tree. The API says who played whom in each round, but
// not which tie feeds which, so we recover that from the teams themselves: a tie
// feeds the next-round tie in which one of its two teams appears again.
//
// That is why we start from the LAST round and walk backwards. Cups like the Copa
// del Rey draw every round separately, so the order of the early rounds is only
// known once the later pairings exist.
export function buildBracketTree(rounds: BracketRound[]): BracketTree {
  const columns = rounds.map((round) => groupIntoMatchups(round.fixtures));

  // For every column: team id -> the tie that team played there.
  const tieOfTeam = columns.map((matchups) => {
    const lookup = new Map<number, Matchup>();
    for (const matchup of matchups) {
      lookup.set(matchup.teamTop.id, matchup);
      lookup.set(matchup.teamBottom.id, matchup);
    }
    return lookup;
  });

  const placed: PlacedMatchup[] = [];
  const links: BracketLink[] = [];
  const alreadyPlaced = new Set<Matchup>();
  let nextFreeRow = 0;

  // Place one tie together with everything that led to it, and return its center.
  // The top team's previous tie is placed first, so it ends up above the bottom
  // team's one and the lines never cross.
  function place(matchup: Matchup, column: number): number {
    alreadyPlaced.add(matchup);

    const feederCenters: number[] = [];
    if (column > 0) {
      for (const team of [matchup.teamTop, matchup.teamBottom]) {
        // No feeder is normal: seeded teams enter later rounds with a bye.
        const feeder = tieOfTeam[column - 1].get(team.id);
        if (feeder && !alreadyPlaced.has(feeder)) {
          feederCenters.push(place(feeder, column - 1));
        }
      }
    }

    let center: number;
    if (feederCenters.length === 0) {
      // A leaf of the tree takes the next free row.
      center = nextFreeRow + 0.5;
      nextFreeRow += 1;
    } else {
      // Halfway between the feeders; with a single one, level with it.
      const lastCenter = feederCenters[feederCenters.length - 1];
      center = (feederCenters[0] + lastCenter) / 2;
    }

    placed.push({ matchup, column, center });
    for (const feederCenter of feederCenters) {
      links.push({
        fromColumn: column - 1,
        fromCenter: feederCenter,
        toCenter: center,
      });
    }
    return center;
  }

  // Ties of the last round pull in their whole history. Whatever is left in the
  // earlier columns has no known continuation yet (the next round is undrawn, or
  // drawn only in part), so it starts a branch of its own below.
  for (let column = columns.length - 1; column >= 0; column--) {
    for (const matchup of columns[column]) {
      if (!alreadyPlaced.has(matchup)) place(matchup, column);
    }
  }

  return {
    rounds: rounds.map((round) => round.round),
    rowCount: nextFreeRow,
    placed,
    links,
  };
}
