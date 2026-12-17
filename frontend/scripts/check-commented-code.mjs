/**
 * Reject commented-out TypeScript code.
 *
 * Each comment is read as text and parsed with the TypeScript compiler. A
 * comment is reported when it parses cleanly and contains a statement that
 * is more than a bare identifier or literal. Prose such as "Return the user."
 * fails to parse and is allowed, while code such as "// const x = 1;" is not.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { extname, join, relative, resolve } from "node:path";
import ts from "typescript";

const ROOT = resolve(".");
const SOURCE_DIRECTORIES = ["src", "eslint", "scripts"];
const EXTENSIONS = new Set([".ts", ".tsx", ".mjs", ".js"]);
const IGNORED_DIRECTORIES = new Set(["node_modules", ".next", "out"]);

/**
 * Collect every source file under the given directory.
 *
 * @param {string} directory Directory to walk.
 * @returns {string[]} Absolute paths of source files.
 */
function sourceFiles(directory) {
  const files = [];
  for (const entry of readdirSync(directory)) {
    const path = join(directory, entry);
    if (IGNORED_DIRECTORIES.has(entry)) {
      continue;
    }
    if (statSync(path).isDirectory()) {
      files.push(...sourceFiles(path));
    } else if (EXTENSIONS.has(extname(path))) {
      files.push(path);
    }
  }
  return files;
}

/**
 * Return the text of a comment without its delimiters.
 *
 * @param {string} raw Comment text including delimiters.
 * @returns {string} The comment body with block-comment asterisks removed.
 */
function commentBody(raw) {
  if (raw.startsWith("//")) {
    return raw.slice(2);
  }
  return raw
    .slice(2, -2)
    .split("\n")
    .map((line) => line.replace(/^\s*\*?/, ""))
    .join("\n");
}

/**
 * Report whether comment text is code rather than prose.
 *
 * @param {string} body Comment body without delimiters.
 * @returns {boolean} True when the body parses as meaningful code.
 */
function looksLikeCode(body) {
  const text = body.trim();
  if (text === "" || text.startsWith("*")) {
    return false;
  }
  const file = ts.createSourceFile(
    "comment.tsx",
    text,
    ts.ScriptTarget.Latest,
    true,
    ts.ScriptKind.TSX,
  );
  if (file.parseDiagnostics.length > 0) {
    return false;
  }
  return file.statements.some((statement) => {
    if (!ts.isExpressionStatement(statement)) {
      return true;
    }
    const expression = statement.expression;
    return !(
      ts.isIdentifier(expression) ||
      ts.isStringLiteral(expression) ||
      ts.isNumericLiteral(expression)
    );
  });
}

/**
 * Find commented-out code in one file.
 *
 * @param {string} path Absolute path of the file.
 * @returns {string[]} One "file:line" entry for each commented-out block.
 */
function findCommentedCode(path) {
  const text = readFileSync(path, "utf8");
  const scanner = ts.createScanner(
    ts.ScriptTarget.Latest,
    false,
    ts.LanguageVariant.JSX,
    text,
  );
  const findings = [];
  for (
    let kind = scanner.scan();
    kind !== ts.SyntaxKind.EndOfFileToken;
    kind = scanner.scan()
  ) {
    if (
      kind === ts.SyntaxKind.SingleLineCommentTrivia ||
      kind === ts.SyntaxKind.MultiLineCommentTrivia
    ) {
      const raw = scanner.getTokenText();
      if (looksLikeCode(commentBody(raw))) {
        const line = text.slice(0, scanner.getTokenStart()).split("\n").length;
        findings.push(`${relative(ROOT, path)}:${line}`);
      }
    }
  }
  return findings;
}

const files = SOURCE_DIRECTORIES.flatMap((directory) =>
  sourceFiles(join(ROOT, directory)),
);
const findings = files.flatMap(findCommentedCode);

if (findings.length > 0) {
  console.error("Commented-out code found:");
  for (const finding of findings) {
    console.error(`  ${finding}`);
  }
  process.exit(1);
}

console.log(`Checked ${files.length} files; no commented-out code.`);
