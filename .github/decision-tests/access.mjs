import { PGlite } from "@electric-sql/pglite";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const db = new PGlite();
const uid = (n) => "00000000-0000-0000-0000-00000000000" + n;
await db.exec(`create role anon;create role authenticated;create schema auth;
create table auth.users(id uuid primary key,email text);
insert into auth.users values ('${uid(1)}','a@example.invalid'),('${uid(2)}','b@example.invalid'),('${uid(3)}','c@example.invalid');
create function auth.uid() returns uuid language sql as $$ select current_setting('test.uid')::uuid $$;`);
const sql = readFileSync("decisions/setup.sql", "utf8")
  .replace("MATT_USER_ID", uid(1))
  .replace("RUSTY_USER_ID", uid(2));
await db.exec(sql);
await db.exec(sql);
const as = async (n) =>
  db.exec(`set role authenticated;set test.uid='${uid(n)}'`);
const get = async () =>
  (await db.query("select fixture_board() as b")).rows[0].b;
const post = (a, r = 0) =>
  db.query("select fixture_post('gather',$1,'body',$2)", [a, r]);
await db.exec("set role anon");
await assert.rejects(get);
await as(3);
await assert.rejects(get);
await assert.rejects(() => post("comment"));
await as(1);
await assert.rejects(() => db.query("select * from fixture_private.events"));
assert.equal(
  (await db.query("select fixture_recipient() as e")).rows[0].e,
  "b@example.invalid",
);
await post("propose");
await assert.rejects(() => post("agree", 1));
await post("propose", 1);
await as(2);
await assert.rejects(() => post("agree", 1));
await post("agree", 2);
await assert.rejects(() => post("implement", 3));
await as(1);
await post("implement", 3);
await post("validate", 4);
await post("reopen", 5);
await post("comment");
assert.equal((await get()).events.length, 7);
console.log("Permission, revision and lifecycle checks passed");
await db.close();
