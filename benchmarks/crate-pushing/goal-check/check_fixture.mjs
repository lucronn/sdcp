import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const source = pathToFileURL(resolve(process.argv[2]) + "/");
const { default: Sokoban } = await import(new URL("Sokoban.js", source));
const { VOID, EMPTY, PLAYER, BLOCK, SUCCESS_BLOCK, levelOneMap } = await import(new URL("constants.js", source));
const game = Object.create(Sokoban.prototype);
game.paintCell = () => {};
let message;
game.context = { fillRect() {}, fillText(text) { message = text; } };

function check(initial, board, won) {
  levelOneMap.splice(0, levelOneMap.length, ...initial);
  game.board = board;
  message = undefined;
  game.render();
  assert.equal(message, won ? "A Winner is You!" : undefined);
}

const assigned = structuredClone(levelOneMap);
const isGoal = cell => cell === VOID || cell === SUCCESS_BLOCK;
const parked = assigned.map(row => row.map(cell => isGoal(cell) ? SUCCESS_BLOCK : cell === BLOCK ? EMPTY : cell));
check(assigned, assigned, false);
check(assigned, parked, true);
check([[EMPTY]], [[EMPTY]], false);
check([[VOID, EMPTY]], [[PLAYER, BLOCK]], false);
check([[SUCCESS_BLOCK, VOID]], [[SUCCESS_BLOCK, VOID]], false);
check([[SUCCESS_BLOCK, VOID]], [[SUCCESS_BLOCK, SUCCESS_BLOCK]], true);
check(Array(7).fill([VOID]), [...Array(6).fill([SUCCESS_BLOCK]), [VOID]], false);
console.log("7 fixture rendering checks passed");
