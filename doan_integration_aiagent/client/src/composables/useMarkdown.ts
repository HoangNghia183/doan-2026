import DOMPurify from 'dompurify';
import { marked } from 'marked';

// Configure marked for inline-friendly output
marked.setOptions({
  breaks: true,   // Convert \n to <br>
  gfm: true,      // GitHub-flavoured markdown (tables, **bold**, etc.)
});

/**
 * Render a markdown string to sanitized HTML.
 * Safe to use with v-html.
 */
export function renderMarkdown(text: string): string {
  if (!text) return '';
  const raw = marked.parse(text) as string;
  return DOMPurify.sanitize(raw, {
    ALLOWED_URI_REGEXP: /^(?:(?:https?|mailto|tel):|[^a-z]|[a-z+.-]+(?:[^a-z+.-:]|$))/i,
    FORBID_TAGS: ['script', 'style', 'iframe', 'object', 'embed', 'form'],
    FORBID_ATTR: ['onerror', 'onload', 'onclick', 'onmouseover', 'style'],
  });
}
