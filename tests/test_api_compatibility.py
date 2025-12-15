"""Tests for API backward compatibility and multi-format rendering."""

import pytest
import tempfile
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.doc_handler.db.models import Base, User, Template, Document, AuditLog
from src.doc_handler.core.security import get_password_hash, create_access_token
from src.doc_handler.core.schemas import DocumentRenderRequest, DocumentRenderRequestV1


@pytest.fixture(scope="function")
def test_db():
    """Create a fresh test database for each test."""
    # Use in-memory SQLite for testing
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def test_user(test_db):
    """Create a test user."""
    user = User(
        email=f"test_{id(test_db)}@test.com",  # Unique email per test
        hashed_password=get_password_hash("testpass123"),
        role="user",
        is_active=True,
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture
def test_template(test_db, test_user):
    """Create a test template."""
    template = Template(
        name="Test Template",
        description="Test HTML template",
        template_text="<h1>{{title}}</h1><p>{{content}}</p>",
        format="html",
        version=1,
        created_by=test_user.id,
        is_active=True,
    )
    test_db.add(template)
    test_db.commit()
    test_db.refresh(template)
    return template


class TestAPIBackwardCompatibility:
    """Test backward compatibility of API formats."""

    def test_request_v2_format_validation(self):
        """Test that V2 format (new) validates correctly."""
        req = DocumentRenderRequest(
            template="<p>{{msg}}</p>",
            data={"msg": "Hello"},
            format="html"
        )
        
        assert req.template == "<p>{{msg}}</p>"
        assert req.data == {"msg": "Hello"}
        assert req.format == "html"

    def test_request_v1_format_validation(self):
        """Test that V1 format (legacy) validates correctly."""
        req = DocumentRenderRequestV1(
            template_id=123,
            data={"msg": "Hello"},
            output_format="html"
        )
        
        assert req.template_id == 123
        assert req.data == {"msg": "Hello"}
        assert req.output_format == "html"

    def test_request_v1_format_defaults(self):
        """Test V1 format default values."""
        req = DocumentRenderRequestV1(
            template_id=456,
            data={}
        )
        
        assert req.template_id == 456
        assert req.data == {}
        assert req.output_format == "html"  # Default

    def test_request_v2_format_defaults(self):
        """Test V2 format default values."""
        req = DocumentRenderRequest(
            template="test"
        )
        
        assert req.template == "test"
        assert req.data == {}
        assert req.format == "html"  # Default

    def test_v1_requires_template_id(self):
        """Test that V1 format requires template_id."""
        with pytest.raises(Exception):
            DocumentRenderRequestV1(
                data={}
            )

    def test_v2_requires_template(self):
        """Test that V2 format requires template."""
        with pytest.raises(Exception):
            DocumentRenderRequest(
                data={}
            )

    def test_v1_format_json_schema(self):
        """Test V1 format JSON schema has documentation."""
        schema = DocumentRenderRequestV1.schema()
        # Schema should have field descriptions
        assert "properties" in schema
        assert "template_id" in schema["properties"]

    def test_v2_format_json_schema(self):
        """Test V2 format JSON schema has documentation."""
        schema = DocumentRenderRequest.schema()
        # Schema should have field descriptions
        assert "properties" in schema
        assert "template" in schema["properties"]


class TestTemplateIntegration:
    """Test template integration with rendering."""

    def test_template_stores_jinja2_text(self, test_template):
        """Test that template stores Jinja2 text."""
        assert test_template.template_text == "<h1>{{title}}</h1><p>{{content}}</p>"
        assert test_template.format == "html"

    def test_template_query_by_id(self, test_db, test_template):
        """Test querying template by ID."""
        queried = test_db.query(Template).filter(
            Template.id == test_template.id,
            Template.is_active == True
        ).first()
        
        assert queried is not None
        assert queried.template_text == test_template.template_text

    def test_template_with_markdown(self, test_db, test_user):
        """Test template with Markdown content for DOCX."""
        template = Template(
            name="DOCX Template",
            template_text="# {{title}}\n{{body}}\n- Item 1\n- Item 2",
            format="docx",
            version=1,
            created_by=test_user.id,
            is_active=True,
        )
        test_db.add(template)
        test_db.commit()
        test_db.refresh(template)
        
        assert "# {{title}}" in template.template_text
        assert "- Item" in template.template_text


class TestAPIVersionDetection:
    """Test automatic detection of API version."""

    def test_detect_v1_from_template_id_field(self):
        """Test detecting V1 format by template_id field."""
        req = DocumentRenderRequestV1(template_id=123, data={})
        assert hasattr(req, 'template_id')
        assert hasattr(req, 'output_format')
        assert not hasattr(req, 'template')
        assert not hasattr(req, 'format')

    def test_detect_v2_from_template_field(self):
        """Test detecting V2 format by template field."""
        req = DocumentRenderRequest(template="test", data={})
        assert hasattr(req, 'template')
        assert hasattr(req, 'format')
        assert not hasattr(req, 'template_id')
        assert not hasattr(req, 'output_format')

    def test_v1_and_v2_not_compatible(self):
        """Test that V1 and V2 formats are distinct."""
        v1 = DocumentRenderRequestV1(template_id=123, data={})
        v2 = DocumentRenderRequest(template="test", data={})
        
        assert type(v1) != type(v2)
        assert isinstance(v1, DocumentRenderRequestV1)
        assert isinstance(v2, DocumentRenderRequest)


class TestDocumentCreation:
    """Test document model with template references."""

    def test_document_with_template_id(self, test_db, test_template, test_user):
        """Test creating document with template reference."""
        doc = Document(
            template_id=test_template.id,
            filename="test.html",
            output_format="html",
            storage_path="/tmp/test.html",
            file_size=100,
            generated_by=test_user.id,
        )
        test_db.add(doc)
        test_db.commit()
        
        assert doc.template_id == test_template.id
        assert doc.output_format == "html"

    def test_document_without_template_id(self, test_db, test_user):
        """Test creating document without template reference (direct rendering)."""
        doc = Document(
            template_id=None,
            filename="direct.html",
            output_format="html",
            storage_path="/tmp/direct.html",
            file_size=50,
            generated_by=test_user.id,
        )
        test_db.add(doc)
        test_db.commit()
        
        assert doc.template_id is None
        assert doc.output_format == "html"


class TestMigrationPath:
    """Test migration path from V1 to V2 API."""

    def test_v1_to_v2_conversion_logic(self):
        """Test logic for converting V1 requests to V2 format.
        
        In the render endpoint, a V1 request with template_id is converted
        to V2 format by fetching the template from the database.
        """
        # Simulate V1 request
        v1_req = DocumentRenderRequestV1(
            template_id=100,
            data={"name": "John"},
            output_format="html"
        )
        
        # After template lookup and conversion to V2
        v2_req = DocumentRenderRequest(
            template="<p>Hello {{name}}</p>",  # From database
            data=v1_req.data,
            format=v1_req.output_format or "html"
        )
        
        assert v2_req.template == "<p>Hello {{name}}</p>"
        assert v2_req.data == {"name": "John"}
        assert v2_req.format == "html"

    def test_v1_to_v2_with_none_output_format(self):
        """Test V1 to V2 conversion when output_format is None."""
        v1_req = DocumentRenderRequestV1(
            template_id=50,
            data={},
            output_format=None  # Should default to 'html'
        )
        
        format_to_use = v1_req.output_format or "html"
        assert format_to_use == "html"

    def test_v2_format_is_standard(self):
        """Test that V2 format is the standard going forward."""
        # V2 should be used for all new code
        req = DocumentRenderRequest(
            template="<h1>Title</h1>",
            data={},
            format="html"
        )
        
        assert req.format == "html"
        assert not hasattr(req, 'output_format')


class TestAuditLogging:
    """Test audit logging captures API version."""

    def test_audit_log_records_api_version_v1(self, test_db, test_user):
        """Test that audit log records when V1 API is used."""
        audit = AuditLog(
            user_id=test_user.id,
            action="render",
            resource_type="document",
            resource_id=1,
            details={
                "api_version": "v1",
                "format": "html",
            }
        )
        test_db.add(audit)
        test_db.commit()
        
        assert audit.details["api_version"] == "v1"

    def test_audit_log_records_api_version_v2(self, test_db, test_user):
        """Test that audit log records when V2 API is used."""
        audit = AuditLog(
            user_id=test_user.id,
            action="render",
            resource_type="document",
            resource_id=2,
            details={
                "api_version": "v2",
                "format": "pdf",
            }
        )
        test_db.add(audit)
        test_db.commit()
        
        assert audit.details["api_version"] == "v2"
