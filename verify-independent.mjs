import {puzzles} from 'cubing/puzzles';import fs from 'node:fs';
const kp=await puzzles['2x2x2'].kpuzzle();let checked=0;
for(const kind of ['deepcubea','alphacube']){
const rows=JSON.parse(fs.readFileSync(`models/full-v1/${kind}-evaluation.json`,'utf8'));
for(const row of rows){if(!row.ok)continue;const after=kp.defaultPattern().applyAlg([...row.scramble,...row.result.moves].join(' '));if(!after.experimentalIsSolved({ignorePuzzleOrientation:true,ignoreCenterOrientation:true}))throw Error(`${kind}: bad solution ${row.index}`);checked++;}}
console.log('Independent cube-engine replay checks passed:',checked);
