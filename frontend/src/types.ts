export type StrengthMode = "conservative" | "balanced" | "aggressive";
export type DisplayMode = "en_zh" | "english_only" | "zh_highlight";

export interface VocabEntry {
  id: string;
  lemmaEn: string;
  phonetic: string;
  pos: string;
  glossZh: string;
  glossTokens: string[];
}

export interface TransformConfig {
  strength: StrengthMode;
  displayMode: DisplayMode;
  minConfidence?: number;
  phraseMaxN: number;
}

export interface Replacement {
  id: string;
  start: number;
  end: number;
  sourceZh: string;
  targetEn: string;
  phonetic: string;
  pos: string;
  learningTier: string;
  score: number;
  renderMode: DisplayMode;
  renderedText: string;
  glossZh: string;
}

export interface TextToken {
  type: "plain" | "replacement";
  text: string;
  replacementId?: string;
}

export interface TransformStats {
  totalCandidates: number;
  totalReplacements: number;
  averageConfidence: number;
  suppressedLowValueCandidates: number;
  suppressedLowValueVocab: number;
}

export interface WordSummary {
  english: string;
  phonetic: string;
  pos: string;
  glossZh: string;
}

export interface TransformResult {
  tokens: TextToken[];
  replacements: Replacement[];
  wordSummaries: WordSummary[];
  stats: TransformStats;
  notices: string[];
  renderedText: string;
  originalText: string;
}

export interface ParseVocabResponse {
  entries: VocabEntry[];
  warnings: string[];
}

export interface PreviewResponse {
  replacements: Replacement[];
  stats: TransformStats;
  notices: string[];
}
