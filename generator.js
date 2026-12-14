function subject(c) {
  return c.code.toUpperCase().replace(/\s/g, "");
}

function overlaps(a, b) {
  return a.d === b.d && a.s < b.e && b.s < a.e;
}

// Smallest groups first. Cap the search so large electives cannot freeze the page.
function generate(groups, prefs) {
  const ranked = [], chosen = [], days = Array.from({length: 6}, () => []);
  let attempts = 0;
  const choices = groups.map(group => group.filter(c => c.slots.length &&
    c.slots.every(s => days[s.d] && s.e > s.s && s.s >= prefs.start &&
      !prefs.off.includes(s.d) && !(s.s < prefs.endBreak && s.e > prefs.startBreak))))
    .sort((a,b) => a.length - b.length);

  function visit(i) {
    if (i === choices.length) {
      let gaps = 0, count = 0;
      for (const day of days) {
        if (!day.length) continue;
        count++;
        const sorted = day.slice().sort((a,b) => a.s - b.s);
        for (let j=1; j<sorted.length; j++) gaps += sorted[j].s - sorted[j-1].e;
      }
      const score = prefs.compact ? count * 10000 + gaps : gaps * 10 + count;
      if (ranked.length < 5 || score < ranked[4].score) {
        ranked.push({score, gaps, count, sections: chosen.slice()});
        ranked.sort((a,b) => a.score - b.score);
        if (ranked.length > 5) ranked.pop();
      }
      return;
    }
    for (const c of choices[i]) {
      if (++attempts > 50000) return;
      let added = 0;
      for (const s of c.slots) {
        const day = days[s.d];
        if (day.length >= prefs.limit || day.some(t => overlaps(s,t))) break;
        day.push(s);
        added++;
      }
      if (added === c.slots.length) {
        chosen.push(c);
        visit(i+1);
        chosen.pop();
      }
      while (added) days[c.slots[--added].d].pop();
    }
  }
  if (groups.length && choices[0].length) visit(0);
  return {ranked, limited: attempts > 50000};
}
if (typeof module !== "undefined") module.exports = {generate};
