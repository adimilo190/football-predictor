// src/shared/EloRankBadge.tsx
// The graphic of an Elo rank: the colour says which rank it is, the number of stars
// says which step. Elite has one big ruby star, Unranked a grey question mark.

import type { TeamElo } from "../backend-requests/responseTypes";

type RankColors = { light: string; dark: string; plate: string };

const RANK_COLORS: Record<string, RankColors> = {
  Bronze: { light: "#e39a5c", dark: "#a35f2a", plate: "#2b1c12" },
  Silver: { light: "#e8edf3", dark: "#98a4b3", plate: "#222a35" },
  Gold: { light: "#ffdf6b", dark: "#d39a16", plate: "#1c2c4f" },
  // Real platinum looks almost like silver, hence the teal.
  Platinum: { light: "#a4f5df", dark: "#2fae97", plate: "#0b302c" },
  Elite: { light: "#ff4d78", dark: "#a80a37", plate: "#2c0814" },
};

// The drawing area; the badge is scaled from it with CSS.
const WIDTH = 96;
const HEIGHT = 40;

type StarProps = {
  centerX: number;
  radius: number;
  colors: RankColors;
};

// A five-pointed star cut into ten triangles, light and dark in turn, which makes it
// look like polished metal.
function Star({ centerX, radius, colors }: StarProps) {
  const centerY = HEIGHT / 2 + radius * 0.08;
  const corners: string[] = [];
  for (let i = 0; i < 10; i++) {
    // Every second corner lies closer to the centre.
    const distance = i % 2 === 0 ? radius : radius * 0.45;
    const angle = (i * Math.PI) / 5 - Math.PI / 2;
    const x = centerX + distance * Math.cos(angle);
    const y = centerY + distance * Math.sin(angle);
    corners.push(`${x.toFixed(2)},${y.toFixed(2)}`);
  }

  return (
    <g>
      {corners.map((corner, i) => (
        <polygon
          key={corner}
          points={`${centerX},${centerY} ${corner} ${corners[(i + 1) % 10]}`}
          fill={i % 2 === 0 ? colors.dark : colors.light}
        />
      ))}
    </g>
  );
}

// Half of a laurel wreath: leaves along an arc on the left side of the badge.
function LaurelBranch({ colors }: { colors: RankColors }) {
  const leaves = [];
  for (let degrees = 100; degrees <= 250; degrees += 25) {
    const angle = (degrees * Math.PI) / 180;
    const x = 23 + 15 * Math.cos(angle);
    const y = 20 + 14 * Math.sin(angle);
    leaves.push(
      <ellipse
        key={degrees}
        cx={x}
        cy={y}
        rx={4.6}
        ry={1.9}
        fill={degrees % 50 === 0 ? colors.light : colors.dark}
        transform={`rotate(${degrees + 65} ${x} ${y})`}
      />,
    );
  }
  return <g>{leaves}</g>;
}

function RankedEmblem({ rank }: { rank: string }) {
  // "Gold 3" -> "Gold" and "3"; "Elite" has no step.
  const [rankName, step] = rank.split(" ");
  const colors = RANK_COLORS[rankName];
  if (!colors) return null;

  const stars = [];
  if (rankName === "Elite") {
    stars.push(
      <Star key={0} centerX={WIDTH / 2} radius={19} colors={colors} />,
    );
  } else {
    const starCount = Number(step);
    const spacing = 18;
    const firstX = WIDTH / 2 - ((starCount - 1) * spacing) / 2;
    for (let i = 0; i < starCount; i++) {
      stars.push(
        <Star
          key={i}
          centerX={firstX + i * spacing}
          radius={10.5}
          colors={colors}
        />,
      );
    }
  }

  return (
    <>
      <rect
        x={1}
        y={1}
        width={WIDTH - 2}
        height={HEIGHT - 2}
        rx={4}
        fill={colors.plate}
        stroke={colors.dark}
        strokeWidth={1.5}
      />
      <LaurelBranch colors={colors} />
      {/* The same branch mirrored to the right side. */}
      <g transform={`translate(${WIDTH} 0) scale(-1 1)`}>
        <LaurelBranch colors={colors} />
      </g>
      {stars}
    </>
  );
}

function UnrankedEmblem() {
  const stripes = "M10 13H36L38 16H13Z M16 19H36L38 22H19Z M22 25H36L38 28H25Z";
  return (
    <>
      <rect
        x={1}
        y={1}
        width={WIDTH - 2}
        height={HEIGHT - 2}
        rx={4}
        fill="#1b1d21"
        stroke="#3a3e45"
        strokeWidth={1.5}
      />
      <path d={stripes} fill="#3a3e45" />
      <path
        d={stripes}
        fill="#3a3e45"
        transform={`translate(${WIDTH} 0) scale(-1 1)`}
      />
      <text
        x={WIDTH / 2}
        y={HEIGHT / 2 + 8}
        textAnchor="middle"
        fontSize={23}
        fontWeight={700}
        fill="#7b818b"
      >
        ?
      </text>
    </>
  );
}

type EloRankBadgeProps = {
  elo: TeamElo;
  // Tailwind size classes; the default fits a table row.
  size?: string;
};

function EloRankBadge({ elo, size = "w-[72px] h-[30px]" }: EloRankBadgeProps) {
  let description = elo.rank;
  if (elo.rating !== null) {
    description = `${elo.rank}, rating ${elo.rating}, ${elo.matches_played} matches`;
  }

  return (
    <svg
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      className={`${size} shrink-0`}
      role="img"
      aria-label={description}
    >
      {/* Shown by the browser when the mouse rests on the badge. */}
      <title>{description}</title>
      {elo.rank === "Unranked" ? (
        <UnrankedEmblem />
      ) : (
        <RankedEmblem rank={elo.rank} />
      )}
    </svg>
  );
}

export default EloRankBadge;
