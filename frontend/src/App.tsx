import { useMemo, useState } from "react";

import { parseVocabFile, previewText, transformText } from "./api";
import type { DisplayMode, PreviewResponse, StrengthMode, TransformConfig, TransformResult, VocabEntry } from "./types";

const strengthLabels: Record<StrengthMode, string> = {
  conservative: "保守（高准确）",
  balanced: "平衡",
  aggressive: "激进（高覆盖）",
};

const displayModeLabels: Record<DisplayMode, string> = {
  en_zh: "英文(中文)并排",
  english_only: "纯英文替换",
  zh_highlight: "保留中文高亮",
};

const initialConfig: TransformConfig = {
  strength: "balanced",
  displayMode: "en_zh",
  phraseMaxN: 4,
};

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
    } catch (e) {
      setError(e instanceof Error ? e.message : "解析词表失败");
    } finally {
      setLoading(null);
    }
  }

  async function runPreview() {
    if (!text.trim()) {
      setError("请先输入小说文本。")
      return;
    }
    if (vocabEntries.length === 0) {
      setError("请先上传并解析词表。")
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
      setError("请先输入小说文本。")
      return;
    }
    if (vocabEntries.length === 0) {
      setError("请先上传并解析词表。")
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
        <p>输入备考词表和中文章节，让语义相近词自动转成英文，边读小说边记单词。</p>
      </header>

      <section className="card grid-two">
        <div>
          <h2>1. 导入词表</h2>
          <p className="helper">支持 CSV/TXT，推荐字段：英文, 词性, 中文释义</p>
          <input
            type="file"
            accept=".csv,.txt"
            onChange={(e) => onVocabFileChange(e.target.files?.[0] ?? null)}
          />
          <p className="meta">已加载词条：{vocabEntries.length}</p>
          {warnings.length > 0 && (
            <ul className="warning-list">
              {warnings.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          )}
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
            学习显示模式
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
              placeholder="留空则按强度自动阈值"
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
          placeholder="粘贴一章中文小说（建议 1k-10k 字）"
        />

        <div className="action-row">
          <button onClick={runPreview} disabled={loading !== null}>
            {loading === "preview" ? "预览中..." : "预览候选替换"}
          </button>
          <button className="primary" onClick={runTransform} disabled={loading !== null}>
            {loading === "transform" ? "转换中..." : "生成沉浸式文本"}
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
          <h2>候选预览（Top 20）</h2>
          <p className="meta">
            候选数 {preview.stats.totalCandidates} / 命中数 {preview.stats.totalReplacements} / 平均置信度 {" "}
            {preview.stats.averageConfidence.toFixed(3)}
          </p>
          <div className="preview-list">
            {preview.replacements.map((item) => (
              <div key={`${item.start}-${item.end}-${item.id}`} className="preview-item">
                <span>{item.sourceZh}</span>
                <span>{item.targetEn}</span>
                <span>{item.score.toFixed(3)}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      {result && (
        <section className="card">
          <h2>4. 阅读结果</h2>
          <p className="meta">
            总候选 {result.stats.totalCandidates} / 替换 {result.stats.totalReplacements} / 平均置信度 {" "}
            {result.stats.averageConfidence.toFixed(3)}
          </p>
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
                          ? `释义: ${replacement.glossZh} | 词性: ${replacement.pos} | 置信度: ${replacement.score.toFixed(3)}`
                          : ""
                      }
                    >
                      {shownText}
                    </button>
                  );
                })}
          </article>
          <p className="helper">提示：点击英文替换词可临时切回中文；鼠标悬停可查看释义和置信度。</p>
        </section>
      )}
    </div>
  );
}
