// REG-36. Only parse the supplied source. Never load it as a module or run it.
import { readFileSync } from "node:fs";
import { parse } from "./vendor/acorn-8.19.2/acorn.mjs";

const { blocks, entity, escaped } = JSON.parse(readFileSync(0, "utf8"));
// Share the two patterns with the JSON-LD checks in validate_local.py.
const entityText = new RegExp(entity, "i");
const escapedText = new RegExp(escaped, "i");
const exposed = text => /[€’]/.test(text) || entityText.test(text);
const residual = text => entityText.test(text) || escapedText.test(text);

function classify([isModule, source]) {
  let review = false;
  let root;
  try {
    root = parse(source, {
      ecmaVersion: "latest",
      sourceType: isModule ? "module" : "script",
      onComment(_block, text) {
        if (exposed(text) || escapedText.test(text)) review = true;
      },
    });
  } catch (error) {
    return error instanceof SyntaxError ? "syntax" : "incomplete";
  }

  // Inspect syntax nodes, including expressions inside template literals.
  // Never infer a slash's role from the characters that precede it.
  const pending = [root];
  while (pending.length) {
    const node = pending.pop();
    if (node.type === "Literal") {
      if (typeof node.value === "string") {
        if (exposed(node.raw)) return "raw";
        if (residual(node.value)) return "decoded";
      } else if (node.regex && (exposed(node.raw) || escapedText.test(node.raw))) {
        review = true;
      }
    } else if (node.type === "TaggedTemplateExpression") {
      // A tag may use raw text, cooked text or neither. Inspect expressions
      // normally, but report a possible issue in the tag's input as a note.
      pending.push(node.tag);
      for (const expression of node.quasi.expressions) pending.push(expression);
      for (const { value } of node.quasi.quasis) {
        if (exposed(value.raw) || escapedText.test(value.raw) ||
            (value.cooked !== null && residual(value.cooked))) review = true;
      }
    } else if (node.type === "TemplateElement") {
      if (exposed(node.value.raw)) return "raw";
      if (residual(node.value.cooked)) return "decoded";
    } else {
      for (const field of Object.values(node)) {
        if (Array.isArray(field)) {
          for (const child of field) if (child?.type) pending.push(child);
        } else if (field?.type) {
          pending.push(field);
        }
      }
    }
  }
  return review ? "review" : "ok";
}

// Only fixed status codes leave this process, never page text or exceptions.
process.stdout.write(JSON.stringify(blocks.map(classify)));
