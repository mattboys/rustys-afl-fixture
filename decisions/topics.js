const questions = [
  [
    "gather",
    "Gather Round byes",
    "Who should sit out Round 6?",
    "Nine games need 18 clubs. North Melbourne and one of Brisbane or Sydney are listed for byes. That needs 20 clubs. All ten Victorian clubs are already required on the field, including six unnamed places.",
    "Which match, bye or Victorian place should change?",
  ],
  [
    "geelong",
    "Geelong & Essendon",
    "Which two meetings should stay?",
    "Geelong hosts in rounds 13 and 22. Essendon hosts in round 23. The clubs must play twice, host once each and meet at least five rounds apart.",
    "Which rounds, hosts and grounds should we keep?",
  ],
  [
    "saints",
    "St. Kilda’s home ground",
    "Can St. Kilda host at the MCG?",
    "Round 3 locks St. Kilda against Collingwood at the MCG. Only Docklands is listed for St. Kilda home games.",
    "Should this be an exception or should the fixture change?",
  ],
  [
    "adelaide",
    "Gather Round grounds",
    "Where should Essendon host Melbourne?",
    "Round 6 puts this game at Adelaide Oval. The match-up requires the MCG, but every Gather Round game must be in South Australia.",
    "Should the pairing change or does a Gather Round exception apply?",
  ],
  [
    "calendar",
    "Dates & TV slots",
    "Which broadcasts are active each week?",
    "Nine weekly slots would give 243 matches. We need 228. Rounds 19–21, 25 and 27 have no game rows. Round 26 only has byes. Exact dates determine rest days and ground clashes.",
    "Share a dated round plan or list the exceptions.",
  ],
  [
    "opponents",
    "Double-ups",
    "Who chooses the remaining opponents?",
    "Eleven clubs have gaps. GWS lists Sydney twice, leaving five distinct opponents. Tasmania has four. Across all clubs there are six more reciprocal pairings to decide.",
    "Can the solver choose, or should we name each pairing?",
  ],
  [
    "travel",
    "Victorian travel",
    "What counts as an interstate trip?",
    "A4 refers to the opponent’s state in one place and the venue in another. A Victorian club can host outside Victoria.",
    "Which interpretation should apply, including Gather Round?",
  ],
  [
    "priority",
    "MCG priority",
    "Does the MCG rule apply in both directions?",
    "The venue list describes match-ups. The home rules specifically mention Carlton or Essendon hosting an MCG club.",
    "Should the rule also apply when the other club hosts?",
  ],
  [
    "sharing",
    "Shared home grounds",
    "Do the same sharing rules apply in Gather Round?",
    "Docklands clubs have conditions on hosting on the same day. They may play at neutral grounds in South Australia.",
    "Should neutral grounds count towards that restriction?",
  ],
  [
    "timing",
    "Moving games",
    "Which times can change?",
    "Locked rows are fixed. NOT LOCKED keeps the pairing and home side. Restricted and unlabelled rows also show times.",
    "Can those times move? Please identify any exceptions.",
  ],
  [
    "byes",
    "Bye totals",
    "Which bye records are correct?",
    "North Melbourne has two explicit byes but one in the summary. Richmond has one reported without a round.",
    "Which rounds should be recorded for each club?",
  ],
  [
    "scoring",
    "Preference scoring",
    "How should we score a better fixture?",
    "P1 rewards opposite roles for same-state partners. P2 rewards interstate home and away alternation. The current option counts successes in playing weeks and skips transitions across byes.",
    "Should we count successes or use proportions? How should byes affect P2?",
  ],
];

export function topics(s) {
  const result = [];
  function add(
    group,
    id,
    title,
    question,
    context,
    prompt = "What should we change or clarify?",
  ) {
    result.push({ group, id, title, question, context, prompt });
  }
  questions.forEach((row, i) =>
    add(i < 4 ? "Blocking the season" : "Decisions needed", ...row),
  );
  add(
    "Other feedback",
    "general",
    "Something else",
    "What have we missed?",
    "Use this space for suggestions about the fixture, the rules or the website.",
  );
  const titles = [
    "Home, away & byes",
    "Away streaks",
    "Interstate away streaks",
    "Victorian away streaks",
    "Interstate grounds",
    "WA trips",
    "Bye spacing",
    "First bye",
    "Last bye",
    "Double-ups",
    "Rematch spacing",
    "Reverse hosting",
    "Days off",
    "Ground clashes",
    "Pair balance",
    "Alternation",
  ];
  Object.entries(s.rules).forEach(([id, rule], i) =>
    add(
      "Rules",
      id.toLowerCase(),
      id + " · " + titles[i],
      "Is this how " + id + " should work?",
      rule,
    ),
  );
  for (let r = 1; r <= s.rounds; r++) {
    const rows = s.locks
      .filter((x) => x.round === r)
      .map((x) =>
        [
          x.time,
          (x.home || x.home_source) + " v " + (x.away || x.away_source),
          x.venue || "Ground open",
          x.status,
        ].join(" · "),
      );
    if (s.byes[r]) rows.push("Bye · " + s.byes[r].join(", "));
    s.bye_choices
      .filter((x) => x.round === r)
      .forEach((x) =>
        rows.push("Bye · " + x.count + " of " + x.teams.join(", ")),
      );
    add(
      "Rounds",
      "round-" + r,
      "Round " + r,
      "What belongs in Round " + r + "?",
      rows.join("\n") || "No matches or byes are listed.",
      "Name the match or bye and the change you suggest.",
    );
  }
  const slug = (name) => name.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  for (const [name, t] of Object.entries(s.teams)) {
    const rivals = [
      ...new Set([...t.regular, ...t.assigned, ...(t.conditional || [])]),
    ];
    add(
      "Clubs",
      "club-" + slug(name),
      name,
      "What should change for " + name + "?",
      [
        t.state + " · " + [t.primary, ...t.secondary].join(", "),
        "Double-ups (" + rivals.length + "/6) · " + rivals.join(", "),
        s.patterns[name]?.join(" "),
      ]
        .filter(Boolean)
        .join("\n"),
    );
  }
  for (const [name, v] of Object.entries(s.venues)) {
    const notes = s.quotas
      .filter((q) => q.venue === name)
      .map(
        (q) =>
          q.home +
          " · " +
          q.count +
          " home games. Fixed rounds · " +
          (q.rounds.join(", ") || "None"),
      );
    add(
      "Grounds",
      "ground-" + slug(name),
      name,
      "What applies at " + name + "?",
      [v.location, ...notes].join("\n"),
    );
  }
  return result;
}
