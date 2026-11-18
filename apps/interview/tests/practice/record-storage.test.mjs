import test from "node:test";
import assert from "node:assert/strict";
import { createRecordStorage } from "../../src/practice/record-storage.js";

const decode = (raw) => {
  const value = JSON.parse(raw);
  if (value?.schema !== 1) throw Error("Unreadable record");
  return value;
};
function memory(raw = null) {
  let current = raw,
    writes = 0,
    failure = null;
  return {
    getItem: () => current,
    setItem: (key, next) => {
      if (failure) throw failure;
      writes++;
      current = next;
    },
    get raw() {
      return current;
    },
    get writes() {
      return writes;
    },
    fail(error) {
      failure = error;
    },
  };
}

test("an unreadable loaded record retains its exact bytes and blocks automatic writes until valid explicit replacement succeeds", () => {
  const raw = '  {"schema":42,"answer":"synthetic content"}  \n';
  const storage = memory(raw),
    records = createRecordStorage(() => storage, "record", decode),
    fallback = { schema: 1, answers: [] };
  assert.equal(records.load(fallback), fallback);
  assert.equal(records.blocked, true);
  assert.equal(records.original(), raw);
  assert.throws(() => records.save({ schema: 1, answers: ["automatic defaults"] }));
  assert.equal(storage.raw, raw);
  assert.equal(storage.writes, 0);
  assert.equal(records.load(fallback), fallback);
  assert.equal(records.blocked, true);
  assert.equal(records.original(), raw);
  assert.throws(() => records.replace({ schema: 99 }));
  assert.equal(records.blocked, true);
  assert.equal(storage.raw, raw);
  storage.fail(new Error("synthetic quota"));
  assert.throws(() => records.replace({ schema: 1, answers: ["explicit imported answer"] }));
  assert.equal(records.blocked, true);
  assert.equal(records.original(), raw);
  assert.equal(storage.raw, raw);
  storage.fail(null);
  records.replace({ schema: 1, answers: ["explicit imported answer"] });
  assert.equal(records.blocked, false);
  assert.deepEqual(decode(storage.raw), { schema: 1, answers: ["explicit imported answer"] });
  assert.equal(records.original(), storage.raw);
  records.save({ schema: 1, answers: ["continued answer"] });
  assert.deepEqual(decode(storage.raw), { schema: 1, answers: ["continued answer"] });
});

test("quota or serialization failures preserve the previous valid record and allow normal saving after recovery", () => {
  const original = ' {"schema":1,"answers":["saved"]} ';
  const storage = memory(original),
    records = createRecordStorage(() => storage, "record", decode);
  assert.deepEqual(records.load({ schema: 1 }), { schema: 1, answers: ["saved"] });
  assert.equal(records.blocked, false);
  const cyclic = { schema: 1 };
  cyclic.loop = cyclic;
  assert.throws(() => records.save(cyclic));
  assert.equal(storage.raw, original);
  assert.equal(records.original(), original);
  assert.equal(records.blocked, false);
  storage.fail(new Error("synthetic quota"));
  assert.throws(() => records.save({ schema: 1, answers: ["new"] }));
  assert.equal(records.original(), original);
  assert.equal(records.blocked, false);
  storage.fail(null);
  records.save({ schema: 1, answers: ["new"] });
  assert.deepEqual(decode(storage.raw), { schema: 1, answers: ["new"] });
  assert.equal(records.blocked, false);
  assert.equal(records.original(), storage.raw);
});

test("storage access failures are caught during loading and empty storage remains writable", () => {
  let unavailable = true;
  const storage = memory();
  const records = createRecordStorage(
    () => {
      if (unavailable) throw new Error("synthetic access restriction");
      return storage;
    },
    "record",
    decode,
  );
  const fallback = { schema: 1, answers: [] };
  assert.equal(records.load(fallback), fallback);
  assert.equal(records.blocked, true);
  assert.equal(records.original(), null);
  assert.throws(() => records.save(fallback));
  unavailable = false;
  assert.throws(() => records.save(fallback));
  assert.equal(storage.writes, 0);
  records.replace(fallback);
  assert.equal(records.blocked, false);
  assert.equal(storage.writes, 1);
  const empty = memory(),
    fresh = createRecordStorage(() => empty, "record", decode);
  assert.equal(fresh.load(fallback), fallback);
  assert.equal(fresh.blocked, false);
  assert.equal(fresh.original(), null);
  fresh.save(fallback);
  assert.equal(empty.writes, 1);
});
