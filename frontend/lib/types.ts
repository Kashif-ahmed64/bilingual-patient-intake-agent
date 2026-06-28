export interface VitalSigns {
  blood_pressure?: string | null;
  heart_rate?: string | null;
  temperature?: string | null;
  weight?: string | null;
  height?: string | null;
}

export interface ClinicalExtraction {
  chief_complaint: string;
  history_of_present_illness: string;
  past_medical_history: string[];
  current_medications: string[];
  allergies: string[];
  vital_signs: VitalSigns;
  urgency: "routine" | "urgent" | "emergency";
  recommended_follow_up?: string | null;
  clinical_notes?: string | null;
}

export interface IntakeRecord {
  id: string;
  transcript_urdu: string;
  transcript_english?: string | null;
  clinical_report: ClinicalExtraction;
  created_at: string;
  processing_time_ms?: number | null;
}

export interface IntakeResponse {
  success: boolean;
  record: IntakeRecord;
  message: string;
}

export interface ErrorResponse {
  success: false;
  error: string;
  detail?: string;
}
