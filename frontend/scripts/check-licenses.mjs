/**
 * Check the declared licenses of production dependencies against policy.
 *
 * The policy matches the backend check: permissive and weak copyleft
 * licenses pass, and anything else, including unknown licenses, fails.
 * Expressions such as "MIT OR Apache-2.0" pass when any option is allowed,
 * and "AND" expressions pass only when every part is allowed.
 */
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";

const ALLOWED = new Set([
  "0BSD",
  "Apache-2.0",
  "BlueOak-1.0.0",
  "BSD-2-Clause",
  "BSD-3-Clause",
  "CC-BY-4.0",
  "CC0-1.0",
  "ISC",
  "LGPL-2.1-or-later",
  "LGPL-3.0-or-later",
  "MIT",
  "MPL-2.0",
  "PSF-2.0",
]);

const root = resolve(".");

/**
 * Return the license expression declared by a package, or an empty string.
 *
 * @param {string} dir Directory of the installed package.
 * @returns {string} The declared license expression.
 */
function declaredLicense(dir) {
  const manifest = JSON.parse(readFileSync(join(dir, "package.json"), "utf8"));
  if (typeof manifest.license === "string") {
    return manifest.license;
  }
  if (manifest.license && typeof manifest.license.type === "string") {
    return manifest.license.type;
  }
  if (Array.isArray(manifest.licenses)) {
    return manifest.licenses.map((item) => item.type).join(" OR ");
  }
  return "";
}

/**
 * Report whether a license expression satisfies the policy.
 *
 * @param {string} expression License expression from a package manifest.
 * @returns {boolean} True when the expression is allowed.
 */
function isAllowed(expression) {
  const cleaned = expression.replace(/[()]/g, "").trim();
  if (cleaned === "") {
    return false;
  }
  return cleaned
    .split(/\s+OR\s+/)
    .some((option) =>
      option.split(/\s+AND\s+/).every((license) => ALLOWED.has(license.trim())),
    );
}

const listing = execFileSync(
  "npm",
  ["ls", "--omit=dev", "--all", "--parseable"],
  { encoding: "utf8" },
);
const dirs = listing
  .split("\n")
  .map((line) => line.trim())
  .filter((line) => line !== "" && resolve(line) !== root);

const violations = [];
for (const dir of dirs) {
  const license = declaredLicense(dir);
  if (!isAllowed(license)) {
    violations.push(`${dir}: ${license || "no license declared"}`);
  }
}

if (violations.length > 0) {
  console.error("Production dependencies with disallowed licenses:");
  for (const violation of violations) {
    console.error(`  ${violation}`);
  }
  process.exit(1);
}

console.log(
  `Checked ${dirs.length} production packages; all licenses allowed.`,
);
