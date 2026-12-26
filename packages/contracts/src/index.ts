export interface Article {
  id: string;
  title: string;
  url: string;
  source_id: string;
  source_name: string;
  language: string;
  published_at: string;
  image_url: string | null;
}

export interface Source {
  id: string;
  name: string;
  language: string;
  homepage: string;
  enabled: boolean;
  last_success_at: string | null;
  last_error: string | null;
}

export interface Feed {
  items: Article[];
  total: number;
  offset: number;
  limit: number;
  revision: number;
  last_checked_at: string | null;
  last_success_at: string | null;
  sources: Source[];
}

export interface RevisionEvent {
  revision: number;
}
