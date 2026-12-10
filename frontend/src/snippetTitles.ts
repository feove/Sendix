import type { CodeSnippetDraft } from './api';

export type Draft = CodeSnippetDraft & {
  number: number;
  customTitle: boolean;
  manualLanguage: boolean;
  due: number;
};

export function newDraft(number: number): Draft {
  return { number, title: 'script-' + number, code: '', language: 'text',
    customTitle: false, manualLanguage: false, due: 0 };
}

// Local syntax hints only. Ambiguous source stays plain text.
export function identify(source: string): string {
  const s = source.trim().slice(0, 10000);
  if (!s) return 'text';
  if (/^[{[]/.test(s)) {
    try { JSON.parse(s); return 'json'; } catch { /* Could be a code block. */ }
  }
  if (/^#!.*\b(bash|sh|zsh)\b/m.test(s)) return 'bash';
  if (/^#!.*\bpython[\d.]*\b/m.test(s)) return 'python';
  if (/^\s*(?:<!doctype\s+html|<(?:html|body|head|div|section|span|button|main|form|p|h[1-6]|ul|a|img|script|style|table)\b[^>]*>)/im.test(s)) return 'html';
  if (/\b(?:System\.(?:out|err)\.print|public\s+static\s+void\s+main|(?:import|package)\s+(?:java[x]?|org|com)\.|(?:public|private|protected)\s+(?:(?:static|final|abstract)\s+)*(?:class|record|enum|interface|void|String|int|double|boolean)\s+\w+|new\s+(?:ArrayList|HashMap|Scanner)\b)/.test(s)) return 'java';
  if (/^\s*(?:(?:async\s+)?def\s+\w+\s*\(|class\s+\w+[^\n]*:|from\s+[\w.]+\s+import\s+|import\s+[\w.]+(?:\s+as\s+\w+)?\s*$|(?:if|for|while|with)\s+[^\n]+:\s*$|print\s*\()/m.test(s)) return 'python';
  if (/^\s*(?:SELECT\s+[\s\S]{1,2000}?\bFROM\b|SELECT\s+\d+\s*;|INSERT\s+INTO\b|UPDATE\s+\S+\s+SET\b|DELETE\s+FROM\b|CREATE\s+(?:TABLE|INDEX|VIEW)\b|ALTER\s+TABLE\b)/im.test(s)) return 'sql';
  if (/^\s*(?:echo\s+|export\s+\w+=|set\s+-[euxo]|(?:sudo\s+)?(?:apt|pacman|curl|chmod|mkdir|grep|cd|ls|git|docker|npm)\s+|(?:if|while)\s+\[)/m.test(s)) return 'bash';
  if (/(?:^|\n)\s*(?:export\s+)?(?:interface\s+\w+|type\s+\w+\s*=|(?:const|let|var)\s+\w+\s*:\s*\w+)|(?:\(|,|\))\s*\w*\s*:\s*(?:string|number|boolean|unknown|any|void)\b/.test(s)) return 'typescript';
  if (/\b(?:console\.(?:log|warn|error)|document\.(?:querySelector|getElementById)|(?:const|let|var)\s+\w+\s*=|function\s+\w+\s*\(|(?:import|export)\s+\{)|=>/.test(s)) return 'javascript';
  if (/^\s*(?:@(?:media|keyframes|import)\b|[.#:\w*][^{};\n]*\{\s*[\w-]+\s*:\s*[^{}]+\})/m.test(s)) return 'css';
  return 'text';
}

function automatic(number: number, language: string) {
  return (language === 'text' ? '' : language + '-') + 'script-' + number;
}

export function changeCode(draft: Draft, code: string, now: number): Draft {
  const language = draft.manualLanguage ? draft.language : 'text';
  return { ...draft, code, language,
    title: draft.customTitle ? draft.title : automatic(draft.number, language),
    due: !draft.manualLanguage && code.trim() ? now + 5000 : 0 };
}

export function chooseLanguage(draft: Draft, language: string): Draft {
  return { ...draft, language, manualLanguage: true, due: 0,
    title: draft.customTitle ? draft.title : automatic(draft.number, language) };
}

export function resolveTitle(draft: Draft, now: number): Draft {
  if (!draft.due || draft.due > now || draft.manualLanguage) return draft;
  const language = identify(draft.code);
  return { ...draft, due: 0, language,
    title: draft.customTitle ? draft.title : automatic(draft.number, language) };
}

export function toSubmission(draft: Draft): CodeSnippetDraft {
  const { title, language, code, number } = resolveTitle(draft, Infinity);
  return { title: title.trim() || automatic(number, language), language, code };
}

export const CODE_LANGUAGES = ['python', 'java', 'bash', 'javascript', 'typescript', 'json', 'html', 'css', 'sql', 'text'] as const;

export function snippetName(item: CodeSnippetDraft, index: number): string {
  return item.title.trim() || `${item.language}-script-${index + 1}`;
}
