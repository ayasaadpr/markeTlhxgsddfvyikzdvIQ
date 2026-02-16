export type UIType = "texte" | "choix_unique" | "choix_multiple";

export type UIOption = {
  id: string;
  label: string;
};

export type UIConfig = {
  type: UIType;
  placeholder?: string;
  aide?: string;
  options?: UIOption[];
};

export type InitPublicResponse = {
  question_init: {
    id: string;
    texte: string;
    ui: UIConfig;
  };
};

export type InitSubmitRequest = {
  reponse: {
    type: "texte";
    texte: string;
  };
};

export type InitSubmitResponse = {
  ok: boolean;
  session_id: string;
};

export type Reponse =
  | { type: "texte"; texte: string }
  | { type: "choix_unique"; option_id: string }
  | { type: "choix_multiple"; option_ids: string[] };

export type ChatMessageRequest = {
  session_id: string;
  reponse: Reponse;
};

export type SSEQuestionPayload = {
  phase_id: string;
  point_id: string;
  question_id: string;
  texte: string;
  ui: UIConfig;
};

export type SSERelancePayload = {
  question: SSEQuestionPayload;
  evaluation: {
    is_sufficient?: boolean;
    confidence?: number;
    missing?: string[];
  };
};
