// Run the pinned JavaScript and TypeScript originals on the records; see scripts/replay_goldens.py.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { register } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
import path from 'node:path';

// the TypeScript sources import "./x.js" for x.ts
register('data:text/javascript,' + encodeURIComponent(`
import { existsSync } from 'node:fs'; import { fileURLToPath } from 'node:url';
export async function resolve(spec, context, next) {
  if (spec.startsWith('.') && spec.endsWith('.js')) {
    const ts = new URL(spec.slice(0, -3) + '.ts', context.parentURL);
    if (existsSync(fileURLToPath(ts))) return next(ts.href, context);
  }
  return next(spec, context);
}`));

const [root, inFile, outFile] = process.argv.slice(2);
const load = (p) => import(pathToFileURL(path.resolve(root, p)).href);
const score = await load('skillcheck/packages/cli/src/core/pipeline/score.ts');
const hash = await load('skillcheck/packages/cli/src/core/pipeline/hash.ts');
const vally = await load('vally/package/dist/compare-stats.js');
const dotnet = await load('dotnet-skills/eng/vally-adapter/adapt.mjs');

const { records, scoreSets } = JSON.parse(readFileSync(inFile, 'utf8'));
const out = records.map(({ w, wo }) => {
  const obs = w.flatMap((task, t) => task.map((x, j) => ({ withSkillPass: !!x, noSkillPass: !!wo[t][j] })));
  const s = score.scorePairedObservations(obs);
  const m = vally.mcNemarTest(obs.map((o) => ({ baselinePassed: o.noSkillPass, treatmentPassed: o.withSkillPass })));
  const votes = w.map((task, t) => Math.sign(task.reduce((a, x, j) => a + Math.sign(x - wo[t][j]), 0)));
  const wins = votes.filter((v) => v > 0).length;
  const losses = votes.filter((v) => v < 0).length;
  return {
    skillcheck: { verdict: s.verdict, ciPp: s.ciPp },
    vally: { p: m.pValue, baselineOnly: m.baselineOnly, treatmentOnly: m.treatmentOnly },
    dotnet: { wins, losses, p: dotnet.signTestPValue(wins, losses) },
  };
});
const rng = hash.seededRandom(1337);
writeFileSync(outFile, JSON.stringify({
  out,
  lcg1337: Array.from({ length: 8 }, () => rng()),
  meanWithCi: scoreSets.map((v) => ({ values: v, ...vally.meanWithCi(v) })),
}));
