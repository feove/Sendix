import { useId, useMemo, useState } from 'react';
import type { CodeSnippetDraft } from './api';
import { translate, type Language } from './i18n';
import './CodeSnippet.css';

export const CODE_LANGUAGES = ['python', 'java', 'bash', 'javascript', 'typescript', 'json', 'html', 'css', 'sql', 'text'] as const;

export function snippetName(item: CodeSnippetDraft, index: number): string {
  return item.title.trim() || `${item.language}-script-${index + 1}`;
}

/** Intentionally renders React text nodes (not HTML), preventing pasted scripts executing. */
function coloredLine(line: string, language: string) {
  if (language === 'text') return <>{line}</>;
  const pattern = /("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|\/\/.*|#.*|\b(?:async|await|break|case|class|const|def|do|else|except|export|false|finally|for|from|function|if|import|in|interface|let|new|null|package|private|protected|public|return|static|throw|true|try|var|void|while|SELECT|FROM|WHERE|INSERT|INTO|UPDATE|DELETE|CREATE|TABLE)\b|\b\d+(?:\.\d+)?\b)/g;
  const parts: Array<{value:string; category:string}> = [];
  let last = 0;
  for (const match of line.matchAll(pattern)) {
    const at = match.index;
    if (at > last) parts.push({value: line.slice(last, at), category: ''});
    const value = match[0];
    const category = value.startsWith('"') || value.startsWith("'") || value.startsWith('`') ? 'string'
      : value.startsWith('#') || value.startsWith('//') ? 'comment'
      : /^\d/.test(value) ? 'number' : 'keyword';
    parts.push({value, category});
    last = at + value.length;
  }
  if (last < line.length) parts.push({value:line.slice(last), category:''});
  // No HTML parsing. Unrecognized tokens remain plain text.
  return <>{parts.map((part, i) => <span key={i} className={part.category ? `codeToken-${part.category}` : undefined}>{part.value}</span>)}</>;
}

// sendix-m19-ui-polish: Both sender and receiver may collapse the code preview.
export function CodePreview({source, language, uiLanguage = 'en'}: {source: string; language: string; uiLanguage?: Language}) {
  const [expanded, setExpanded] = useState(true);
  const previewId = useId();
  const lines = useMemo(() => source.replace(/\r\n?/g, '\n').split('\n'), [source]);
  return <div className="sendixCodePreviewWrapper">
    <div className="sendixCodePreviewToolbar">
      <span className="sendixCodePreviewLanguage">{language}</span>
      <button type="button" className="sendixCodePreviewToggle"
        aria-expanded={expanded} aria-controls={previewId}
        onClick={() => setExpanded(current => !current)}>
        <svg width="15" height="15" viewBox="0 0 24 24" aria-hidden="true"
          fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          {expanded ? <path d="m18 15-6-6-6 6"/> : <path d="m6 9 6 6 6-6"/>}
        </svg>
        {translate(uiLanguage, expanded ? 'hidePreview' : 'showPreview')}
      </button>
    </div>
    {expanded && <div className="sendixCodePreview" id={previewId}
      role="region" aria-label={`${language} ${translate(uiLanguage, 'codePreview')}`}>
      <div className="sendixCodePre">{lines.map((line, i) => <div className="sendixCodeLine" key={i}>
        <span className="sendixCodeLineNumber" aria-hidden="true">{i + 1}</span>
        <code>{coloredLine(line, language)}</code>
      </div>)}</div>
    </div>}
  </div>;
}

export default function CodeSnippetEditor({draft, index, onChange, onRemove, disabled, uiLanguage = 'en'}: {
  draft: CodeSnippetDraft;
  index: number;
  onChange: (next: CodeSnippetDraft) => void;
  onRemove: () => void;
  disabled: boolean;
  uiLanguage?: Language;
}) {
  return <div className="sendixCodeEditor">
    <div className="itemHeading"><strong>{snippetName(draft, index)}</strong>
      <button type="button" className="removeMinus" disabled={disabled} onClick={onRemove} aria-label={`${translate(uiLanguage, 'removeSnippet')} ${index+1}`}>
        <span className="removeMinusGlyph" aria-hidden="true"/>
      </button>
    </div>
    <div className="sendixCodeOptions">
      <input aria-label={translate(uiLanguage, 'codeTitle')} maxLength={120} value={draft.title}
        placeholder={snippetName({...draft,title:''},index)} disabled={disabled}
        onChange={event=>onChange({...draft,title:event.target.value})}/>
      <select aria-label={translate(uiLanguage, 'codeLanguage')} value={draft.language} disabled={disabled}
        onChange={event=>onChange({...draft,language:event.target.value})}>
        {CODE_LANGUAGES.map(language=><option key={language} value={language}>{language}</option>)}
      </select>
    </div>
    <textarea className="sendixCodeTextarea" aria-label={`${translate(uiLanguage, 'codeSource')} ${index + 1}`} value={draft.code}
      placeholder={translate(uiLanguage, 'codePlaceholder')} maxLength={10000} spellCheck={false} disabled={disabled}
      onChange={event=>onChange({...draft,code:event.target.value})}/>
    {draft.code && <CodePreview source={draft.code} language={draft.language} uiLanguage={uiLanguage}/>}
  </div>;
}
