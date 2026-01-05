"""测试URL解析功能"""
import pytest
from adreviewer.utils.url_parser import (
    extract_page_id_from_url,
    extract_page_info_from_url,
    validate_confluence_url
)


class TestExtractPageInfoFromUrl:
    """测试从URL提取页面信息"""

    def test_extract_from_display_url_with_space_and_title(self):
        """测试从/display/路径提取space和title"""
        url = "https://wiki.example.com/display/LIGAL/Decisions"
        info = extract_page_info_from_url(url)
        assert info["page_id"] is None
        assert info["space_key"] == "LIGAL"
        assert info["title"] == "Decisions"

    def test_extract_from_display_url_with_plus_signs(self):
        """测试从/display/路径提取带+号的title"""
        url = "https://wiki.example.com/display/TEAM/Page+Title+Here"
        info = extract_page_info_from_url(url)
        assert info["page_id"] is None
        assert info["space_key"] == "TEAM"
        assert info["title"] == "Page Title Here"

    def test_extract_from_display_url_with_percent_encoding(self):
        """测试从/display/路径提取URL编码的title"""
        url = "https://wiki.example.com/display/TEAM/Page%20Title%20Here"
        info = extract_page_info_from_url(url)
        assert info["page_id"] is None
        assert info["space_key"] == "TEAM"
        assert info["title"] == "Page Title Here"

    def test_extract_from_display_url_with_query_params(self):
        """测试从/display/路径提取，带查询参数"""
        url = "https://wiki.example.com/display/TEAM/Page+Title?foo=bar"
        info = extract_page_info_from_url(url)
        assert info["page_id"] is None
        assert info["space_key"] == "TEAM"
        assert info["title"] == "Page Title"

    def test_extract_page_id_from_spaces_url(self):
        """测试从/spaces/路径提取page_id"""
        url = "https://wiki.example.com/spaces/TEAM/pages/123456789/Page+Title"
        info = extract_page_info_from_url(url)
        assert info["page_id"] == "123456789"
        assert info["space_key"] is None
        assert info["title"] is None

    def test_extract_page_id_from_query_param(self):
        """测试从查询参数提取page_id"""
        url = "https://wiki.example.com/display/SPACE/Page?pageId=111222333"
        info = extract_page_info_from_url(url)
        assert info["page_id"] == "111222333"
        assert info["space_key"] is None
        assert info["title"] is None

    def test_direct_page_id(self):
        """测试直接输入页面ID"""
        info = extract_page_info_from_url("123456789")
        assert info["page_id"] == "123456789"
        assert info["space_key"] is None
        assert info["title"] is None


class TestExtractPageIdFromUrl:
    """测试从URL提取页面ID"""

    def test_extract_from_spaces_url(self):
        """测试从/spaces/路径提取"""
        url = "https://wiki.example.com/spaces/TEAM/pages/123456789/Page+Title"
        assert extract_page_id_from_url(url) == "123456789"

    def test_extract_from_wiki_spaces_url(self):
        """测试从/wiki/spaces/路径提取"""
        url = "https://example.atlassian.net/wiki/spaces/DEV/pages/987654321/My+Page"
        assert extract_page_id_from_url(url) == "987654321"

    def test_extract_from_query_param(self):
        """测试从查询参数提取"""
        url = "https://wiki.example.com/pages/viewpage.action?pageId=111222333"
        assert extract_page_id_from_url(url) == "111222333"

    def test_extract_from_display_url(self):
        """测试从display URL提取"""
        url = "https://wiki.example.com/display/SPACE/Page+Title?pageId=444555666"
        assert extract_page_id_from_url(url) == "444555666"

    def test_direct_page_id(self):
        """测试直接输入页面ID"""
        assert extract_page_id_from_url("123456789") == "123456789"

    def test_url_without_protocol(self):
        """测试没有协议的URL"""
        url = "wiki.example.com/pages/123456789/Page+Title"
        assert extract_page_id_from_url(url) == "123456789"

    def test_url_with_trailing_slash(self):
        """测试带尾部斜杠的URL"""
        url = "https://wiki.example.com/pages/123456789/"
        assert extract_page_id_from_url(url) == "123456789"

    def test_url_with_query_params(self):
        """测试带查询参数的URL"""
        url = "https://wiki.example.com/pages/123456789/Page?param=value"
        assert extract_page_id_from_url(url) == "123456789"

    def test_invalid_url_raises_error(self):
        """测试无效URL抛出错误"""
        with pytest.raises(ValueError, match="Cannot extract page"):
            extract_page_id_from_url("https://wiki.example.com/invalid/path")

    def test_empty_url_raises_error(self):
        """测试空URL抛出错误"""
        with pytest.raises(ValueError, match="URL cannot be empty"):
            extract_page_id_from_url("")


class TestValidateConfluenceUrl:
    """测试Confluence URL验证"""

    def test_valid_spaces_url(self):
        """测试有效的/spaces/ URL"""
        url = "https://wiki.example.com/spaces/TEAM/pages/123456789/Page+Title"
        assert validate_confluence_url(url) is True

    def test_valid_wiki_url(self):
        """测试有效的/wiki/ URL"""
        url = "https://example.atlassian.net/wiki/spaces/DEV/pages/123456789"
        assert validate_confluence_url(url) is True

    def test_valid_display_url(self):
        """测试有效的/display/ URL"""
        url = "https://wiki.example.com/display/SPACE/Page+Title"
        assert validate_confluence_url(url) is True

    def test_valid_viewpage_url(self):
        """测试有效的viewpage.action URL"""
        url = "https://wiki.example.com/pages/viewpage.action?pageId=123456789"
        assert validate_confluence_url(url) is True

    def test_valid_page_id(self):
        """测试有效的页面ID"""
        assert validate_confluence_url("123456789") is True

    def test_invalid_url(self):
        """测试无效URL"""
        assert validate_confluence_url("https://google.com") is False

    def test_empty_url(self):
        """测试空URL"""
        assert validate_confluence_url("") is False

    def test_url_without_protocol(self):
        """测试没有协议的URL"""
        url = "wiki.example.com/wiki/spaces/TEAM/pages/123456789"
        assert validate_confluence_url(url) is True
