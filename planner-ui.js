function replaceSection(old, next) {
  return {...JSON.parse(JSON.stringify(next)), id:old.id, color:old.color, note:old.note};
}
function alternatives(c) {
  const seen = new Set();
  return CATALOG.concat(lib, [c]).filter(x => {
    if (subject(x)!==subject(c) || seen.has(String(x.sec))) return false;
    seen.add(String(x.sec));
    return true;
  });
}
function clearOptions() {
  $("optionsList").replaceChildren();
}
$("builder").oninput = clearOptions;
$("generate").onclick = () => {
  const out = $("optionsList");
  clearOptions();
  if (!courses.length) {
    out.textContent = "Add one section of each subject first.";
    return;
  }
  if (new Set(courses.map(subject)).size !== courses.length) {
    out.textContent = "Remove duplicate subjects before generating.";
    return;
  }
  const startBreak = tm($("breakFrom").value), endBreak = tm($("breakTo").value);
  if (($("breakFrom").value || $("breakTo").value) && !(endBreak > startBreak)) {
    out.textContent = "Set both break times with the end after the start.";
    return;
  }
  const {ranked,limited} = generate(courses.map(alternatives), {
    start:tm($("earliest").value)||0, startBreak, endBreak,
    off:Array.from(document.querySelectorAll(".fdc:checked"), el => +el.value),
    limit:+$("daily").value, compact:$("priority").value==="days"
  });
  out.textContent = (limited ? "Search limit reached. Results may be incomplete. " : "") +
    (ranked.length ? "Choose a schedule for " + $("pl").selectedOptions[0].text + "." :
      "No match found. Check for missing times or relax your preferences.");
  ranked.forEach(({sections,count,gaps},i) => {
    const card = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = (i+1)+". "+count+" class days · "+gaps+" min weekly gaps";
    card.append(summary);
    for (const c of sections) {
      const p = document.createElement("p");
      p.textContent = c.code+" · Sec "+c.sec+" · "+slotTxt(c)+" "+(c.lecturer||"");
      card.append(p);
    }
    const button = document.createElement("button");
    button.textContent = "Apply to active plan";
    button.onclick = () => {
      courses = courses.map(c => replaceSection(c,sections.find(x => subject(x)===subject(c))));
      sv(planKey,courses);
      render();
      search();
    };
    card.append(button);
    out.append(card);
  });
};
$("fd").addEventListener("change",clearOptions);
