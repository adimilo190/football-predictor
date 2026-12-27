// src/pages/cup-bracket/CupBracket.tsx
// Draws a cup competition as a tournament tree: one COLUMN per round (left to
// right, earliest round first), and every tie halfway between the two ties its
// teams came from, joined to them by lines.
//
// Which tie belongs next to which is decided in bracketTree.ts, in abstract
// rows. This file turns rows into pixels: cards are positioned absolutely over an
// SVG that holds the connecting lines, and overflow-x-auto lets a long competition
// scroll sideways instead of squashing the columns.

import { useQuery } from "@tanstack/react-query";
import { getBracket } from "../../backend-requests/competitions";
import { buildBracketTree } from "./bracketTree";
import type { BracketTree, PlacedMatchup } from "./bracketTree";
import MatchCard from "../../shared/MatchCard";

const CARD_WIDTH = 230;
const COLUMN_GAP = 40;
const COLUMN_WIDTH = CARD_WIDTH + COLUMN_GAP;
// Space reserved for a card, measured from MatchCard at the largest root font.
// A two-legged tie is taller: it adds the "1 / 2 / Σ" header and a second date.
const SINGLE_LEG_HEIGHT = 96;
const TWO_LEG_HEIGHT = 140;
const CARD_GAP = 12;

function cardHeight(placed: PlacedMatchup): number {
  return placed.matchup.legs.length > 1 ? TWO_LEG_HEIGHT : SINGLE_LEG_HEIGHT;
}

// Pixels per row: the smallest value at which no two cards of a column overlap.
// Computed rather than fixed, because a two-legged semi-final in a single-leg cup
// has plenty of room anyway and must not stretch the whole first round.
function findRowHeight(tree: BracketTree): number {
  let rowHeight = SINGLE_LEG_HEIGHT + CARD_GAP;
  for (let column = 0; column < tree.rounds.length; column++) {
    const inColumn = tree.placed
      .filter((placed) => placed.column === column)
      .sort((a, b) => a.center - b.center);
    for (let i = 0; i < inColumn.length; i++) {
      const height = cardHeight(inColumn[i]);
      // The first and last card must also fit inside the drawing's edges.
      const roomAbove = inColumn[i].center;
      const roomBelow = tree.rowCount - inColumn[i].center;
      const edgeRoom = Math.min(roomAbove, roomBelow);
      rowHeight = Math.max(rowHeight, (height + CARD_GAP) / 2 / edgeRoom);
      if (i > 0) {
        const distance = inColumn[i].center - inColumn[i - 1].center;
        const needed = (height + cardHeight(inColumn[i - 1])) / 2 + CARD_GAP;
        rowHeight = Math.max(rowHeight, needed / distance);
      }
    }
  }
  return rowHeight;
}

type CupBracketProps = {
  leagueId: string;
  season: number;
};

function CupBracket({ leagueId, season }: CupBracketProps) {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["bracket", leagueId, season],
    queryFn: () => getBracket(leagueId, season),
  });

  if (isLoading) return <p>Loading...</p>;
  if (isError) return <p>Failed to load bracket</p>;
  if (!data) return null;
  if (data.length === 0) return <p>No knockout stage for this season yet</p>;

  const tree = buildBracketTree(data);
  const rowHeight = findRowHeight(tree);
  const width = tree.rounds.length * COLUMN_WIDTH - COLUMN_GAP;
  const height = tree.rowCount * rowHeight;
  const hasFinal = tree.rounds.includes("Final");

  return (
    <div className="p-4">
      {!hasFinal && (
        <p className="mb-4 text-sm">
          Later rounds appear here once their pairings are known.
        </p>
      )}
      <div className="overflow-x-auto pb-4">
        <div style={{ width }} className="mx-auto">
          <div className="flex mb-2" style={{ gap: COLUMN_GAP }}>
            {tree.rounds.map((round) => (
              <h3
                key={round}
                className="font-semibold text-center shrink-0"
                style={{ width: CARD_WIDTH }}
              >
                {round}
              </h3>
            ))}
          </div>
          <div className="relative" style={{ height }}>
            <svg
              width={width}
              height={height}
              className="absolute inset-0 text-gray-600"
              aria-hidden="true"
            >
              {tree.links.map((link) => {
                // Out of the earlier card, up or down in the middle of the gap,
                // into the later card.
                const startX = link.fromColumn * COLUMN_WIDTH + CARD_WIDTH;
                const middleX = startX + COLUMN_GAP / 2;
                const endX = startX + COLUMN_GAP;
                const fromY = link.fromCenter * rowHeight;
                const toY = link.toCenter * rowHeight;
                return (
                  <path
                    key={`${link.fromColumn}-${link.fromCenter}`}
                    d={`M ${startX} ${fromY} H ${middleX} V ${toY} H ${endX}`}
                    fill="none"
                    stroke="currentColor"
                    strokeWidth={2}
                  />
                );
              })}
            </svg>
            {tree.placed.map((placed) => (
              <div
                key={`${placed.column}-${placed.matchup.teamTop.id}-${placed.matchup.teamBottom.id}`}
                className="absolute -translate-y-1/2"
                style={{
                  left: placed.column * COLUMN_WIDTH,
                  top: placed.center * rowHeight,
                  width: CARD_WIDTH,
                }}
              >
                <MatchCard matchup={placed.matchup} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default CupBracket;
