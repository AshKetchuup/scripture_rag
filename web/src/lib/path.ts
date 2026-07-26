/**
 * The learning path. Static for now — a first shape to walk, not the final
 * curriculum. Each stage seeds the chat with its own opening question.
 */

export interface Stage {
  slug: string;
  numeral: string;
  sanskrit: string;
  title: string;
  chapters: string;
  summary: string;
  question: string;
}

export const STAGES: Stage[] = [
  {
    slug: "vishada",
    numeral: "I",
    sanskrit: "Viṣāda",
    title: "The despondency",
    chapters: "Chapters 1–2",
    summary:
      "Arjuna sets down his bow between the two armies. The Gītā begins not with an answer but with a collapse.",
    question: "Why does Arjuna refuse to fight, and how does Krishna first answer him?",
  },
  {
    slug: "karma",
    numeral: "II",
    sanskrit: "Karma",
    title: "Action without clinging",
    chapters: "Chapters 3–5",
    summary:
      "Work is unavoidable; attachment to its fruit is not. The Gītā's most quoted and most misread teaching.",
    question: "What does the Gita say about doing your duty without attachment to the results?",
  },
  {
    slug: "dhyana",
    numeral: "III",
    sanskrit: "Dhyāna",
    title: "The steadied mind",
    chapters: "Chapters 6–8",
    summary:
      "Seat, breath, and a mind drawn back each time it wanders. What steadiness actually looks like from the inside.",
    question: "How does the Gita describe the practice and the marks of a steady mind?",
  },
  {
    slug: "vibhuti",
    numeral: "IV",
    sanskrit: "Vibhūti",
    title: "The vision",
    chapters: "Chapters 9–11",
    summary:
      "Krishna names himself in all things, then shows Arjuna a form he immediately begs to have withdrawn.",
    question: "What does Arjuna see in the universal form, and why does it terrify him?",
  },
  {
    slug: "bhakti",
    numeral: "V",
    sanskrit: "Bhakti",
    title: "The way of love",
    chapters: "Chapters 12–15",
    summary:
      "Of the paths laid out, which does Krishna call dearest — and what does he ask of the one who walks it?",
    question: "Which devotee is dearest to Krishna, and why is bhakti called the easier path?",
  },
  {
    slug: "moksha",
    numeral: "VI",
    sanskrit: "Mokṣa",
    title: "The release",
    chapters: "Chapters 16–18",
    summary:
      "The three guṇas sorted, the teaching gathered, and a last instruction: having heard all this, act as you choose.",
    question: "What is Krishna's final instruction to Arjuna in chapter 18?",
  },
];
