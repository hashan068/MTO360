import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import ts from 'typescript';

const root = join(process.cwd(), 'src', 'features');
const publishedContract = /^@\/features\/([^/]+)\/(api|types)(?:\/|$)/;
const transitionalAuthContract = '@/features/auth/store/authStore';
const violations = [];

function visitDirectory(directory) {
  for (const entry of readdirSync(directory)) {
    const filename = join(directory, entry);
    if (statSync(filename).isDirectory()) {
      visitDirectory(filename);
      continue;
    }
    if (!/\.[cm]?[jt]sx?$/.test(entry)) continue;

    const ownModule = relative(root, filename).split(sep)[0];
    const source = ts.createSourceFile(filename, readFileSync(filename, 'utf8'), ts.ScriptTarget.Latest, true);
    source.forEachChild((node) => {
      if (!ts.isImportDeclaration(node) || !ts.isStringLiteral(node.moduleSpecifier)) return;
      const specifier = node.moduleSpecifier.text;
      const crossModule = specifier.match(/^@\/features\/([^/]+)/)?.[1];
      if (!crossModule || crossModule === ownModule) return;
      const published = publishedContract.exec(specifier);
      if ((published && published[1] === crossModule) || specifier === transitionalAuthContract) return;
      const line = source.getLineAndCharacterOfPosition(node.getStart()).line + 1;
      violations.push(`${relative(process.cwd(), filename)}:${line}: ${ownModule} imports private ${crossModule} module path ${specifier}`);
    });
  }
}

visitDirectory(root);
if (violations.length > 0) {
  console.error(`Feature boundary violations:\n${violations.join('\n')}`);
  process.exitCode = 1;
} else {
  console.log('Feature module boundaries are valid.');
}
