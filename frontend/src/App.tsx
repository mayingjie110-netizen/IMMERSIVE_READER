import { useMemo, useState } from "react";

import { parseVocabFile, previewText, transformText } from "./api";
import type {
  DisplayMode,
  PreviewResponse,
  StrengthMode,
  TransformConfig,
  TransformResult,
  VocabEntry,
  WordSummary,
} from "./types";

const strengthLabels: Record<StrengthMode, string> = {
  conservative: "保守（高准确）",
  balanced: "均衡",
  aggressive: "激进（高覆盖）",
};

const displayModeLabels: Record<DisplayMode, string> = {
  en_zh: "英文（中文）并排",
  english_only: "仅替换为英文",
  zh_highlight: "保留中文高亮",
};

const tierLabels: Record<string, string> = {
  advanced: "进阶",
  intermediate: "提升",
  core: "基础",
};

const initialConfig: TransformConfig = {
  strength: "balanced",
  displayMode: "en_zh",
  phraseMaxN: 4,
};

type ExportFormat = "txt" | "html";

function NoticeList({ notices }: { notices: string[] }) {
  if (notices.length === 0) {
    return null;
  }

  return (
    <ul className="warning-list">
      {notices.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  );
}

function formatWordSummary(item: WordSummary): string {
  const phonetic = item.phonetic ? ` [${item.phonetic}]` : "";
  const pos = item.pos ? ` ${item.pos}` : "";
  return `${item.english}${phonetic}${pos} ${item.glossZh}`.trim();
}

function escapeHtml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function buildExportFilename(format: ExportFormat): string {
  const timestamp = new Date().toISOString().replaceAll(":", "-");
  return `immersive-reader-${timestamp}.${format}`;
}

function buildTextExport(result: TransformResult): string {
  const parts = ["学习版文本", result.renderedText];

  if (result.notices.length > 0) {
    parts.push("", "提示", ...result.notices.map((item) => `- ${item}`));
  }

  if (result.wordSummaries.length > 0) {
    parts.push("", "单词总结", ...result.wordSummaries.map(formatWordSummary));
  }

  return parts.join("\n");
}

function buildHtmlExport(result: TransformResult): string {
  const tokenHtml = result.tokens
    .map((token) => {
      if (token.type === "plain") {
        return escapeHtml(token.text);
      }
      return `<span class="replacement">${escapeHtml(token.text)}</span>`;
    })
    .join("");

  const noticesHtml =
    result.notices.length > 0
      ? `<section class="panel"><h2>提示</h2><ul>${result.notices
          .map((item) => `<li>${escapeHtml(item)}</li>`)
          .join("")}</ul></section>`
      : "";

  const wordsHtml =
    result.wordSummaries.length > 0
      ? `<section class="panel"><h2>单词总结</h2><div class="word-list">${result.wordSummaries
          .map((item) => `<div class="word-item">${escapeHtml(formatWordSummary(item))}</div>`)
          .join("")}</div></section>`
      : "";

  return `<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Immersive Reader Export</title>
    <style>
      :root {
        color-scheme: light;
        --page: #f6f2e8;
        --panel: #fffdf7;
        --line: #d4cfbf;
        --text: #1f241f;
        --sub: #5a6257;
        --accent-soft: #d5efdf;
        --accent-text: #14613f;
      }
      * { box-sizing: border-box; }
      body {
        margin: 0;
        padding: 32px 18px;
        background: linear-gradient(120deg, #f6f2e8, #f0e6d3);
        color: var(--text);
        font-family: "Source Han Sans SC", "Noto Sans SC", "Segoe UI", sans-serif;
      }
      .wrap {
        width: min(920px, 100%);
        margin: 0 auto;
        display: grid;
        gap: 16px;
      }
      .panel {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: 18px;
      }
      h1, h2 {
        margin: 0 0 12px;
      }
      h1 { font-size: 28px; }
      h2 { font-size: 18px; }
      .meta {
        color: var(--sub);
        font-size: 13px;
      }
      .result {
        white-space: pre-wrap;
        word-break: break-word;
        line-height: 1.95;
        font-size: 19px;
        font-family: "Source Han Serif SC", "Noto Serif SC", serif;
        background: #fffcf5;
        border: 1px solid #e0d9c7;
        border-radius: 10px;
        padding: 16px;
      }
      .replacement {
        padding: 0 2px;
        font-weight: 600;
        color: var(--accent-text);
        background: linear-gradient(180deg, transparent 57%, var(--accent-soft) 57%);
      }
      ul {
        margin: 0;
        padding-left: 20px;
      }
      .word-list {
        display: grid;
        gap: 8px;
      }
      .word-item {
        border: 1px solid var(--line);
        border-radius: 8px;
        background: #fffef9;
        padding: 10px 12px;
        line-height: 1.6;
        font-size: 14px;
      }
    </style>
  </head>
  <body>
    <main class="wrap">
      <section class="panel">
        <h1>Immersive Reader 导出结果</h1>
        <p class="meta">导出时间：${escapeHtml(new Date().toLocaleString("zh-CN"))}</p>
      </section>
      <section class="panel">
        <h2>学习版文本</h2>
        <div class="result">${tokenHtml}</div>
      </section>
      ${noticesHtml}
      ${wordsHtml}
    </main>
  </body>
</html>`;
}

function downloadExport(result: TransformResult, format: ExportFormat): void {
  const content = format === "html" ? buildHtmlExport(result) : buildTextExport(result);
  const mimeType = format === "html" ? "text/html;charset=utf-8" : "text/plain;charset=utf-8";
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = buildExportFilename(format);
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export default function App() {
  const [vocabEntries, setVocabEntries] = useState<VocabEntry[]>([]);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [text, setText] = useState("");
  const [config, setConfig] = useState<TransformConfig>(initialConfig);
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [result, setResult] = useState<TransformResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<"vocab" | "preview" | "transform" | null>(null);
  const [showOriginal, setShowOriginal] = useState(false);
  const [revealedIds, setRevealedIds] = useState<Set<string>>(new Set());
  const [exportFormat, setExportFormat] = useState<ExportFormat>("txt");

  const replacementMap = useMemo(() => {
    const map = new Map<string, TransformResult["replacements"][number]>();
    result?.replacements.forEach((item) => map.set(item.id, item));
    return map;
  }, [result]);

  async function onVocabFileChange(file: File | null) {
    if (!file) {
      return;
    }

    setError(null);
    setLoading("vocab");
    try {
      const resp = await parseVocabFile(file);
      setVocabEntries(resp.entries);
      setWarnings(resp.warnings);
      setPreview(null);
      setResult(null);
      setShowOriginal(false);
      setRevealedIds(new Set());
      setExportFormat("txt");
    } catch (e) {
      setError(e instanceof Error ? e.message : "解析词表失败");
    } finally {
      setLoading(null);
    }
  }

  async function runPreview() {
    if (!text.trim()) {
      setError("请先输入待转换文本。");
      return;
    }
    if (vocabEntries.length === 0) {
      setError("请先上传并解析词表。");
      return;
    }

    setError(null);
    setLoading("preview");
    try {
      const resp = await previewText({ text, vocabEntries, config, limit: 20 });
      setPreview(resp);
    } catch (e) {
      setError(e instanceof Error ? e.message : "预览失败");
    } finally {
      setLoading(null);
    }
  }

  async function runTransform() {
    if (!text.trim()) {
      setError("请先输入待转换文本。");
      return;
    }
    if (vocabEntries.length === 0) {
      setError("请先上传并解析词表。");
      return;
    }

    setError(null);
    setLoading("transform");
    try {
      const resp = await transformText({ text, vocabEntries, config });
      setResult(resp);
      setShowOriginal(false);
      setRevealedIds(new Set());
    } catch (e) {
      setError(e instanceof Error ? e.message : "转换失败");
    } finally {
      setLoading(null);
    }
  }

  function toggleReplacement(id: string) {
    setRevealedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  }

  return (
    <div className="page">
      <header className="hero">
        <h1>Immersive Reader</h1>
        <p>
          把中文文本转换成更适合记单词的学习版本，系统会优先展示更值得记忆的英文替换，并在生成后汇总出现过的英文单词。
        </p>
      </header>

      <section className="card grid-two">
        <div>
          <h2>1. 导入词表</h2>
          <p className="helper">支持 CSV 和 TXT，推荐字段顺序：英文、音标、词性、中文释义。</p>
          <p className="helper">系统会自动过滤低学习价值词，并优先选择更适合学习的表达。</p>
          <input
            type="file"
            accept=".csv,.txt"
            onChange={(e) => onVocabFileChange(e.target.files?.[0] ?? null)}
          />
          <p className="meta">已加载词条：{vocabEntries.length}</p>
          {warnings.length > 0 && <NoticeList notices={warnings} />}
        </div>

        <div>
          <h2>2. 替换配置</h2>
          <label>
            替换强度
            <select
              value={config.strength}
              onChange={(e) =>
                setConfig((prev) => ({ ...prev, strength: e.target.value as StrengthMode }))
              }
            >
              {Object.entries(strengthLabels).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>

          <label>
            显示模式
            <select
              value={config.displayMode}
              onChange={(e) =>
                setConfig((prev) => ({ ...prev, displayMode: e.target.value as DisplayMode }))
              }
            >
              {Object.entries(displayModeLabels).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>

          <label>
            短语最大长度（1-4）
            <input
              type="number"
              min={1}
              max={4}
              value={config.phraseMaxN}
              onChange={(e) =>
                setConfig((prev) => ({
                  ...prev,
                  phraseMaxN: Math.min(4, Math.max(1, Number(e.target.value) || 1)),
                }))
              }
            />
          </label>

          <label>
            最低置信度（可选）
            <input
              type="number"
              min={0}
              max={1}
              step={0.01}
              placeholder="留空时按替换强度自动计算"
              value={config.minConfidence ?? ""}
              onChange={(e) => {
                const raw = e.target.value.trim();
                setConfig((prev) => ({
                  ...prev,
                  minConfidence: raw ? Math.min(1, Math.max(0, Number(raw))) : undefined,
                }));
              }}
            />
          </label>
        </div>
      </section>

      <section className="card">
        <h2>3. 输入文本</h2>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={12}
          placeholder="粘贴一段中文文本，建议按章节或片段处理。"
        />

        <div className="action-row">
          <button onClick={runPreview} disabled={loading !== null}>
            {loading === "preview" ? "预览中..." : "预览学习重点"}
          </button>
          <button className="primary" onClick={runTransform} disabled={loading !== null}>
            {loading === "transform" ? "转换中..." : "生成学习版文本"}
          </button>
          {result && (
            <button onClick={() => setShowOriginal((prev) => !prev)}>
              {showOriginal ? "返回替换文本" : "一键还原原文"}
            </button>
          )}
        </div>

        {error && <p className="error">{error}</p>}
      </section>

      {preview && (
        <section className="card">
          <h2>学习优先预览（Top 20）</h2>
          <p className="meta">
            候选数 {preview.stats.totalCandidates} / 过滤候选 {preview.stats.suppressedLowValueCandidates} /
            过滤词表 {preview.stats.suppressedLowValueVocab} / 命中数 {preview.stats.totalReplacements} /
            平均评分 {preview.stats.averageConfidence.toFixed(3)}
          </p>
          <NoticeList notices={preview.notices} />
          <div className="preview-list">
            {preview.replacements.map((item) => (
              <div key={`${item.start}-${item.end}-${item.id}`} className="preview-item">
                <span>{item.sourceZh}</span>
                <span>
                  {item.targetEn}
                  {item.phonetic ? ` [${item.phonetic}]` : ""}
                </span>
                <span>{tierLabels[item.learningTier] ?? item.learningTier}</span>
                <span>{item.score.toFixed(3)}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {result && (
        <section className="card">
          <h2>4. 学习结果</h2>
          <p className="meta">
            候选数 {result.stats.totalCandidates} / 过滤候选 {result.stats.suppressedLowValueCandidates} /
            过滤词表 {result.stats.suppressedLowValueVocab} / 替换数 {result.stats.totalReplacements} /
            平均评分 {result.stats.averageConfidence.toFixed(3)}
          </p>
          <NoticeList notices={result.notices} />
          <div className="export-row">
            <label className="export-control">
              导出格式
              <select
                value={exportFormat}
                onChange={(e) => setExportFormat(e.target.value as ExportFormat)}
              >
                <option value="txt">TXT</option>
                <option value="html">HTML</option>
              </select>
            </label>
            <button type="button" onClick={() => downloadExport(result, exportFormat)}>
              导出学习结果
            </button>
          </div>
          <article className="result-text">
            {showOriginal
              ? result.originalText
              : result.tokens.map((token, idx) => {
                  if (token.type === "plain") {
                    return <span key={`plain-${idx}`}>{token.text}</span>;
                  }

                  const replacement = token.replacementId ? replacementMap.get(token.replacementId) : undefined;
                  const isRevealed = token.replacementId ? revealedIds.has(token.replacementId) : false;
                  const shownText = isRevealed && replacement ? replacement.sourceZh : token.text;

                  return (
                    <button
                      key={`rep-${token.replacementId}-${idx}`}
                      type="button"
                      className="replacement"
                      onClick={() => token.replacementId && toggleReplacement(token.replacementId)}
                      title={
                        replacement
                          ? `释义: ${replacement.glossZh} | 音标: ${replacement.phonetic || "无"} | 词性: ${replacement.pos} | 层级: ${tierLabels[replacement.learningTier] ?? replacement.learningTier} | 评分: ${replacement.score.toFixed(3)}`
                          : ""
                      }
                    >
                      {shownText}
                    </button>
                  );
                })}
          </article>
          {result.wordSummaries.length > 0 && (
            <div className="word-summary">
              <h3>单词总结</h3>
              <div className="word-summary-list">
                {result.wordSummaries.map((item) => (
                  <div
                    key={`${item.english}-${item.pos}-${item.glossZh}`}
                    className="word-summary-item"
                  >
                    {formatWordSummary(item)}
                  </div>
                ))}
              </div>
            </div>
          )}
          <p className="helper">点击替换后的英文可临时切回中文；悬停可查看释义、音标、词性和评分。</p>
        </section>
      )}
    </div>
  );
}
