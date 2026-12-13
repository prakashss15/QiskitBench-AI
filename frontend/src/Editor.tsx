import { Editor, DiffEditor, loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor/esm/vs/editor/editor.api.js";
import "monaco-editor/esm/vs/basic-languages/python/python.contribution.js";
import Worker from "monaco-editor/esm/vs/editor/editor.worker.js?worker";
self.MonacoEnvironment = { getWorker: () => new Worker() };
loader.config({ monaco });
const options = {
  minimap: { enabled: false },
  fontSize: 13,
  automaticLayout: true,
  scrollBeyondLastLine: false,
  tabSize: 4,
};
export function CodeEditor({
  code,
  onChange,
  readOnly = false,
}: {
  code: string;
  onChange: (v: string) => void;
  readOnly?: boolean;
}) {
  return (
    <Editor
      height="390px"
      language="python"
      theme="vs-dark"
      value={code}
      onChange={(v) => onChange(v ?? "")}
      options={{ ...options, readOnly }}
    />
  );
}
export function CodeDiff({ before, after }: { before: string; after: string }) {
  return (
    <DiffEditor
      height="360px"
      language="python"
      original={before}
      modified={after}
      theme="vs-dark"
      options={{ ...options, readOnly: true, renderSideBySide: true }}
    />
  );
}
