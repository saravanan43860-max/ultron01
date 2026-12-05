import { readFileSync } from "node:fs";

const manifest = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
const lockPath = new URL("../package-lock.json", import.meta.url);
let lock;
try {
  lock = JSON.parse(readFileSync(lockPath, "utf8"));
} catch (error) {
  throw new Error("package-lock.json is missing or invalid; regenerate it with npm install.", { cause: error });
}

if (lock.lockfileVersion !== 3) {
  throw new Error(`Expected npm lockfile version 3, got ${lock.lockfileVersion}.`);
}

const lockedRoot = lock.packages?.[""];
if (!lockedRoot) throw new Error("package-lock.json has no root package metadata.");

for (const section of ["dependencies", "devDependencies", "optionalDependencies"]) {
  const declared = manifest[section] ?? {};
  const locked = lockedRoot[section] ?? {};
  const declaredNames = Object.keys(declared).sort();
  const lockedNames = Object.keys(locked).sort();
  if (JSON.stringify(declaredNames) !== JSON.stringify(lockedNames)) {
    throw new Error(`${section} names differ between package.json and package-lock.json.`);
  }
  for (const [name, range] of Object.entries(declared)) {
    if (locked[name] !== range) {
      throw new Error(`${name} range differs between package.json and package-lock.json.`);
    }
    const entry = lock.packages[`node_modules/${name}`];
    if (!entry?.version || !entry?.integrity) {
      throw new Error(`${name} is missing a pinned version or integrity hash in package-lock.json.`);
    }
  }
}

console.log("package.json and package-lock.json are consistent.");
