"""adb may return success even when AndroidJUnitRunner reports failed tests."""
import re,sys
from pathlib import Path

def require_success(text):
    if not re.search(r'\bOK\s*\(\s*[1-9]\d*\s+tests?\s*\)',text):
        raise ValueError('Android instrumentation did not report successful tests')
    if re.search(r'FAILURES!!!|INSTRUMENTATION_FAILED|Process crashed|shortMsg=|FAILURE',text):
        raise ValueError('Android instrumentation reported failure')
    if not re.search(r'INSTRUMENTATION_CODE:\s*-1\b',text):
        raise ValueError('Android instrumentation completion status missing')
if __name__=='__main__':
    require_success(Path(sys.argv[1]).read_text())
    print('Android instrumentation result reports successful nonempty test suite')
