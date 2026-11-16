Fetch content from a URL and convert HTML to markdown format.

This tool converts HTML to markdown and returns other text and JSON unchanged.
For binary content such as PDFs, it returns an error with download and conversion guidance.
After receiving the markdown, you MUST synthesize the information into a natural, helpful response for the user.

Args:
- url: The URL to fetch (must be a valid HTTP/HTTPS URL)
- timeout: Request timeout in seconds (default: 30)

Returns: Dictionary containing:
    - success: Whether the request succeeded - url: The final URL after redirects - markdown_content: HTML converted to markdown, or other text unchanged - status_code: HTTP status code - content_length: Length of the markdown content in characters

IMPORTANT: After using this tool:
1. Read through the markdown content
2. Extract relevant information that answers the user's question
3. Synthesize this into a clear, natural language response
4. NEVER show the raw markdown to the user unless specifically requested
