import { useId, useMemo, useState } from 'react';
import { translate, type Language } from './i18n';
import { CODE_LANGUAGES, changeCode, chooseLanguage, toSubmission, type Draft } from './snippetTitles';
import './CodeSnippet.css';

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
  draft: Draft;
  index: number;
  onChange: (next: Draft) => void;
  onRemove: () => void;
  disabled: boolean;
  uiLanguage?: Language;
}) {
  return <div className="sendixCodeEditor">
    <div className="itemHeading"><strong className="scriptTitle">{draft.title.trim() || 'script-' + draft.number}</strong>
      <button type="button" className="removeMinus" disabled={disabled} onClick={onRemove} aria-label={`${translate(uiLanguage, 'removeSnippet')} ${index+1}`}>
        <span className="removeMinusGlyph" aria-hidden="true"/>
      </button>
    </div>
    <div className="sendixCodeOptions">
      <label className="scriptTitleField">
        <span className="scriptLabel">{translate(uiLanguage, 'codeTitle')}
          {draft.due > 0 && !draft.customTitle && <span className="titleActivity" role="status">
            <i aria-hidden="true"/>{translate(uiLanguage, 'suggesting')}
          </span>}
        </span>
        <input aria-label={translate(uiLanguage, 'codeTitle')} maxLength={120} value={draft.title}
          placeholder={'script-' + draft.number} disabled={disabled}
          onChange={event => onChange({...draft, title: event.target.value, customTitle: true})}
          onBlur={() => {
            if (!draft.title.trim()) onChange({...draft, customTitle: false, title: toSubmission({...draft, due: 0}).title});
          }}/>
      </label>
      <select aria-label={translate(uiLanguage, 'codeLanguage')} value={draft.language} disabled={disabled}
        onChange={event=>onChange(chooseLanguage(draft, event.target.value))}>
        {CODE_LANGUAGES.map(language=><option key={language} value={language}>{language}</option>)}
      </select>
    </div>
    <textarea className="sendixCodeTextarea" aria-label={`${translate(uiLanguage, 'codeSource')} ${index + 1}`} value={draft.code}
      placeholder={translate(uiLanguage, 'codePlaceholder')} maxLength={10000} spellCheck={false} disabled={disabled}
      onChange={event=>onChange(changeCode(draft, event.target.value, Date.now()))}/>
    {draft.code && <CodePreview source={draft.code} language={draft.language} uiLanguage={uiLanguage}/>}
  </div>;
}
