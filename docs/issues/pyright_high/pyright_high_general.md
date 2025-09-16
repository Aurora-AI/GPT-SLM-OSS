# Pyright High Priority diagnostics for <general>

Suggested action: verify imports, add typing stubs or update package layout so pyright can resolve internal symbols.

- Line 2 **error** reportAttributeAccessIssue: "KnowledgeBaseService" is unknown import symbol
- Line 3 **error** reportAttributeAccessIssue: "get_current_user" is unknown import symbol
- Line 5 **error** reportAttributeAccessIssue: "ETPGeneratorService" is unknown import symbol
- Line 6 **error** reportAttributeAccessIssue: "KnowledgeBaseService" is unknown import symbol
- Line 7 **error** reportAttributeAccessIssue: "router" is unknown import symbol
- Line 11 **error** reportAttributeAccessIssue: "router" is unknown import symbol
- Line 1 **error** reportAttributeAccessIssue: "get_current_user" is unknown import symbol
- Line 7 **error** reportAttributeAccessIssue: "get_session" is unknown import symbol
- Line 5 **error** reportAttributeAccessIssue: "get_current_user" is unknown import symbol
- Line 4 **error** reportAttributeAccessIssue: "ETPGeneratorService" is unknown import symbol
- Line 5 **error** reportAttributeAccessIssue: "ETPRequest" is unknown import symbol
- Line 17 **error** reportAttributeAccessIssue: "KnowledgeBaseService" is unknown import symbol
- Line 1 **error** reportAttributeAccessIssue: "KnowledgeBaseService" is unknown import symbol
- Line 2 **error** reportAttributeAccessIssue: "ETPGeneratorService" is unknown import symbol
- Line 5 **error** reportAttributeAccessIssue: "knowledge_router" is unknown import symbol
- Line 1 **warning** reportMissingModuleSource: Import "redis" could not be resolved from source
- Line 9 **warning** reportMissingImports: Import "confluent_kafka" could not be resolved
- Line 141 **warning** reportMissingImports: Import "neo4j" could not be resolved
- Line 21 **warning** reportMissingImports: Import "confluent_kafka" could not be resolved
- Line 49 **warning** reportMissingImports: Import "aurora_platform.graph.neo4j_client" could not be resolved
- Line 5 **error** reportAttributeAccessIssue: "async_sessionmaker" is unknown import symbol
- Line 4 **warning** reportMissingModuleSource: Import "redis" could not be resolved from source
- Line 7 **warning** reportMissingImports: Import "backend.app.core.cortex_logger" could not be resolved
- Line 5 **warning** reportMissingImports: Import "backend.app.core.cortex_logger" could not be resolved
- Line 2 **error** reportAttributeAccessIssue: "KnowledgeBaseService" is unknown import symbol
- Line 7 **error** reportAttributeAccessIssue: "mapped_column" is unknown import symbol
- Line 7 **error** reportAttributeAccessIssue: "mapped_column" is unknown import symbol
- Line 7 **error** reportAttributeAccessIssue: "mapped_column" is unknown import symbol
- Line 7 **error** reportAttributeAccessIssue: "mapped_column" is unknown import symbol
- Line 8 **error** reportAttributeAccessIssue: "Hit" is unknown import symbol
- Line 10 **warning** reportMissingModuleSource: Import "jose" could not be resolved from source
- Line 10 **warning** reportMissingModuleSource: Import "jose.jwt" could not be resolved from source
- Line 11 **warning** reportMissingModuleSource: Import "passlib.context" could not be resolved from source
- Line 5 **warning** reportMissingImports: Import "backend.app.services.docparser.main" could not be resolved
- Line 4 **warning** reportMissingImports: Import "confluent_kafka" could not be resolved
- Line 5 **warning** reportMissingImports: Import "py2neo" could not be resolved
- Line 6 **warning** reportMissingImports: Import "confluent_kafka" could not be resolved
- Line 7 **warning** reportMissingImports: Import "py2neo" could not be resolved

---
Proposed fixes:
- For missing third-party modules: add to dev-requirements or add stubs (e.g., types-redis) in pyproject/requirements, or add `# type: ignore` where acceptable.
- For unknown internal symbols: check package import paths, prefer package-qualified imports (aurora_platform.xxx) or add `__init__.py` / typing stubs.
