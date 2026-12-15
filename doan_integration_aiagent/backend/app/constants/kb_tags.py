"""Tag conventions for KB RAG filtering (customer vs staff)."""

# Staff assistant / internal: docs must match at least one (OR) in search_knowledge_base
STAFF_KB_TAGS = ("staff", "policy", "onboarding", "operations")

# Customer RAG excludes documents overlapping these tags (see RAGEngine.retrieve_context)
CUSTOMER_KB_EXCLUDE_TAGS = ("staff",)
