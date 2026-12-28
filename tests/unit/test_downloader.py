# pylint: skip-file
"""Unit tests for alibabacloud_oss_v2.downloader."""
import errno
import io
import os
import shutil
import tempfile
import unittest
from unittest.mock import Mock

from alibabacloud_oss_v2 import models, defaults
from alibabacloud_oss_v2.downloader import Downloader, DownloadAPIClient, DownloadError, _DownloaderDelegate
from alibabacloud_oss_v2.checkpoint import DownloadCheckpoint


def _make_result(cls, **kwargs):
    obj = cls(**kwargs)
    obj.status = 'OK'
    obj.status_code = 200
    obj.request_id = 'mock-request-id'
    obj.headers = kwargs.get('headers', {})
    return obj


class _MockStreamBody:
    """Simulates a response body with iter_bytes()."""

    def __init__(self, data, fail_after=None):
        self._data = data
        self._fail_after = fail_after
        self._pos = 0
        self.is_closed = False
        self.content_length = len(data)

    def iter_bytes(self, **kwargs):
        block_size = kwargs.get('block_size', 8192)
        yielded = 0
        while self._pos < len(self._data):
            if self._fail_after is not None and yielded >= self._fail_after:
                raise IOError('mock stream error')
            end = min(self._pos + block_size, len(self._data))
            chunk = self._data[self._pos:end]
            self._pos = end
            yielded += len(chunk)
            yield chunk

    def close(self):
        self.is_closed = True


class _AlwaysFailStreamBody:
    """A stream body that always fails on iter_bytes."""

    def __init__(self, content_length):
        self.is_closed = False
        self.content_length = content_length

    def iter_bytes(self, **kwargs):
        raise IOError('persistent stream failure')

    def close(self):
        self.is_closed = True


class _MockDownloadClient(DownloadAPIClient):
    """Mock client for testing Downloader."""

    def __init__(self, data, fail_stream_after=None, always_fail_stream=False):
        self._data = data
        self._fail_stream_after = fail_stream_after
        self._always_fail_stream = always_fail_stream
        self.head_calls = 0
        self.get_calls = 0

    def head_object(self, request, **kwargs):
        self.head_calls += 1
        return _make_result(
            models.HeadObjectResult,
            content_length=len(self._data),
            headers={'Content-Length': str(len(self._data))},
        )

    def get_object(self, request, **kwargs):
        self.get_calls += 1

        # Parse range header
        start = 0
        end = len(self._data) - 1
        if request.range_header:
            # format: bytes=start-end
            range_str = request.range_header.replace('bytes=', '')
            parts = range_str.split('-')
            start = int(parts[0])
            if parts[1]:
                end = int(parts[1])

        chunk = self._data[start:end + 1]

        if self._always_fail_stream:
            body = _AlwaysFailStreamBody(len(chunk))
        else:
            body = _MockStreamBody(chunk, fail_after=self._fail_stream_after)

        result = _make_result(
            models.GetObjectResult,
            content_length=len(chunk),
            headers={
                'Content-Length': str(len(chunk)),
                'Content-Range': f'bytes {start}-{end}/{len(self._data)}'
            },
        )
        result.body = body
        return result


class TestDownloaderBasicFlow(unittest.TestCase):
    """Tests basic download paths."""

    def test_single_part_download(self):
        """File smaller than part_size downloads in one GET."""
        data = b'\xab' * 1024  # 1 KB
        client = _MockDownloadClient(data)
        downloader = Downloader(client, part_size=6 * 1024 * 1024, parallel_num=1)

        buf = io.BytesIO()
        request = models.GetObjectRequest(bucket='test-bucket', key='test-key')
        result = downloader.download_to(request, buf)

        self.assertEqual(len(data), result.written)
        self.assertEqual(data, buf.getvalue())
        self.assertEqual(1, client.head_calls)

    def test_multi_part_download(self):
        """File larger than part_size downloads in multiple GETs."""
        part_size = 1024
        data = b'\xcd' * (part_size * 3 + 500)
        client = _MockDownloadClient(data)
        downloader = Downloader(client, part_size=part_size, parallel_num=1)

        buf = io.BytesIO()
        request = models.GetObjectRequest(bucket='test-bucket', key='test-key')
        result = downloader.download_to(request, buf)

        self.assertEqual(len(data), result.written)
        self.assertEqual(data, buf.getvalue())
        # 1 head + multiple gets (4 parts: 3 full + 1 tail)
        self.assertEqual(4, client.get_calls)

    def test_download_to_file(self):
        """download_file writes data to a local file."""
        data = b'\xef' * 2048
        client = _MockDownloadClient(data)
        downloader = Downloader(client, part_size=6 * 1024 * 1024, parallel_num=1)

        filepath = os.path.join(tempfile.gettempdir(), 'test_dl.bin')
        request = models.GetObjectRequest(bucket='test-bucket', key='test-key')
        try:
            result = downloader.download_file(request, filepath)
            self.assertEqual(len(data), result.written)
            with open(filepath, 'rb') as f:
                self.assertEqual(data, f.read())
        finally:
            if os.path.exists(filepath):
                os.remove(filepath)


class TestDownloadWriter(unittest.TestCase):
    def setUp(self):
        self.data = bytes(range(251)) * 12
        self.client = _MockDownloadClient(self.data)
        self.progress = []
        self.request = models.GetObjectRequest(
            bucket='test-bucket', key='test-key',
            progress_fn=lambda inc, written, total: self.progress.append(inc),
        )

    def test_short_writes_complete_each_part(self):
        class ShortWriter(io.BytesIO):
            def write(self, data):
                return super().write(data[:37])

        for parallel_num in (1, 3):
            with self.subTest(parallel_num=parallel_num):
                self.progress.clear()
                writer = ShortWriter()
                result = Downloader(self.client, part_size=1024, parallel_num=parallel_num).download_to(
                    self.request, writer)
                self.assertEqual(self.data, writer.getvalue())
                self.assertEqual(len(self.data), result.written)
                self.assertEqual(result.written, sum(self.progress))

    def test_non_seekable_writer_uses_sequential_writes(self):
        class SequentialWriter(io.BytesIO):
            def seekable(self):
                return False

            def seek(self, *args):
                raise io.UnsupportedOperation('seek')

        writer = SequentialWriter()
        result = self.client.get_object(self.request)
        self.client.get_object = Mock(side_effect=[result, AssertionError('unexpected GET')])
        Downloader(self.client, parallel_num=3).download_to(self.request, writer)
        self.assertEqual(self.data, writer.getvalue())
        self.client.get_object.assert_called_once()

    def test_failed_writes_do_not_retry_get_object(self):
        class FailingWriter(io.BytesIO):
            def write(self, data):
                if isinstance(outcome, Exception):
                    raise outcome
                return outcome

        for outcome in (0, None, -1, len(self.data) + 1, OSError('disk full')):
            with self.subTest(outcome=outcome):
                client = _MockDownloadClient(self.data)
                result = client.get_object(self.request)
                # Bound the regression even if a local failure retries the GET.
                client.get_object = Mock(side_effect=[result, AssertionError('unexpected GET')])
                with self.assertRaises(DownloadError) as caught:
                    Downloader(client, parallel_num=1).download_to(self.request, FailingWriter())
                self.assertIsInstance(caught.exception.unwrap(), OSError)
                self.assertEqual(1, client.get_object.call_count)
                self.assertTrue(result.body.is_closed)
                self.assertEqual([], self.progress)

    def test_close_failure_does_not_mask_local_write_error(self):
        write_error = OSError(errno.ENOSPC, 'disk full')

        class FailingWriter(io.BytesIO):
            def write(self, data):
                if self.tell() == 0:
                    return super().write(data[:1])
                raise write_error

        result = self.client.get_object(self.request)
        result.body.close = Mock(side_effect=OSError('response close failed'))
        self.client.get_object = Mock(side_effect=[result, AssertionError('unexpected GET')])

        with FailingWriter() as writer:
            with self.assertRaises(DownloadError) as caught:
                Downloader(self.client, parallel_num=1).download_to(self.request, writer)
            self.assertEqual(self.data[:1], writer.getvalue())

        self.assertIs(write_error, caught.exception.unwrap())
        self.client.get_object.assert_called_once()
        result.body.close.assert_called_once_with()
        self.assertEqual([], self.progress)

    def test_close_failure_does_not_fail_successful_download(self):
        response = self.client.get_object(self.request)
        response.body.close = Mock(side_effect=OSError('response close failed'))
        self.client.get_object = Mock(side_effect=[response, AssertionError('unexpected GET')])

        with io.BytesIO() as writer:
            result = Downloader(self.client, parallel_num=1).download_to(self.request, writer)
            self.assertEqual(self.data, writer.getvalue())

        self.assertEqual(len(self.data), result.written)
        self.assertEqual(len(self.data), sum(self.progress))
        self.client.get_object.assert_called_once()
        response.body.close.assert_called_once_with()


class TestDownloaderNoProgressRetry(unittest.TestCase):
    """Tests that persistent stream failures don't loop forever (Bug 5 fix)."""

    def test_progress_fn_called(self):
        """progress_fn receives correct increments."""
        data = b'\xab' * 1024
        client = _MockDownloadClient(data)
        downloader = Downloader(client, part_size=6 * 1024 * 1024, parallel_num=1)

        progress_data = []

        def _progress(increment, written, total):
            progress_data.append((increment, written, total))

        buf = io.BytesIO()
        request = models.GetObjectRequest(bucket='test-bucket', key='test-key', progress_fn=_progress)
        result = downloader.download_to(request, buf)

        self.assertEqual(len(data), result.written)
        self.assertGreater(len(progress_data), 0)
        # Last entry should have written == total
        self.assertEqual(progress_data[-1][1], len(data))


class TestDownloaderTempSymlink(unittest.TestCase):
    """Tests that an existing symlink at the temporary path is removed."""

    def test_temp_symlink_removed(self):
        data = b'\xab' * 2048
        client = _MockDownloadClient(data)
        downloader = Downloader(client, part_size=6 * 1024 * 1024, parallel_num=1,
                                use_temp_file=True)

        tmpdir = tempfile.mkdtemp()
        filepath = os.path.join(tmpdir, 'target.bin')
        target = os.path.join(tmpdir, 'linktarget.bin')
        temp_path = filepath + defaults.DEFAULT_TEMP_FILE_SUFFIX
        with open(target, 'wb') as f:
            f.write(b'original')
        try:
            os.symlink(target, temp_path)
        except (OSError, NotImplementedError):
            self.skipTest('symbolic link not supported')

        request = models.GetObjectRequest(bucket='test-bucket', key='test-key')
        try:
            result = downloader.download_file(request, filepath)
            self.assertEqual(len(data), result.written)
            # The temporary symlink is replaced by a regular file at the final path.
            self.assertFalse(os.path.islink(filepath))
            with open(filepath, 'rb') as f:
                self.assertEqual(data, f.read())
            # The original symlink target is untouched.
            with open(target, 'rb') as f:
                self.assertEqual(b'original', f.read())
        finally:
            for path in (filepath, target, temp_path):
                if os.path.islink(path) or os.path.exists(path):
                    os.remove(path)
            os.rmdir(tmpdir)


class TestDownloaderTempRegularFileKept(unittest.TestCase):
    """Tests that a regular file at the temporary path is not removed by check_destination."""

    def test_temp_regular_file_kept(self):
        data = b'\xab' * 2048
        client = _MockDownloadClient(data)
        downloader = Downloader(client, part_size=6 * 1024 * 1024, parallel_num=1,
                                use_temp_file=True)

        tmpdir = tempfile.mkdtemp()
        filepath = os.path.join(tmpdir, 'target.bin')
        temp_path = filepath + defaults.DEFAULT_TEMP_FILE_SUFFIX
        original = b'partial-download-content'
        with open(temp_path, 'wb') as f:
            f.write(original)

        try:
            request = models.GetObjectRequest(bucket='test-bucket', key='test-key')
            delegate = downloader._delegate(request)
            delegate.check_destination(filepath)

            # A regular file at the temp path must be preserved untouched.
            self.assertTrue(os.path.exists(temp_path))
            self.assertFalse(os.path.islink(temp_path))
            with open(temp_path, 'rb') as f:
                self.assertEqual(original, f.read())
        finally:
            for path in (filepath, temp_path):
                if os.path.islink(path) or os.path.exists(path):
                    os.remove(path)
            os.rmdir(tmpdir)


class TestDownloadCheckpointValidDestinationPath(unittest.TestCase):
    """Tests that a checkpoint is invalidated when the destination file is missing or too small."""

    def test_size_check(self):
        part_size = 128
        offset = 256
        length = 1234

        tmpdir = tempfile.mkdtemp()
        filepath = os.path.join(tmpdir, 'dest.bin')
        headers = {
            'Content-Length': str(length),
            'Last-Modified': 'Wed, 01 Jan 2025 00:00:00 GMT',
            'ETag': '"source-etag"',
        }
        request = models.GetObjectRequest(bucket='test-bucket', key='test-key')

        try:
            # missing destination file
            cp = DownloadCheckpoint(request=request, filepath=filepath,
                                    basedir=os.path.join(tmpdir, 'cp'),
                                    headers=headers, part_size=part_size)
            cp.doffset = offset
            cp.dcrc64 = 0
            cp.dump()
            cp.load()
            self.assertFalse(cp.loaded)

            # destination file smaller than offset
            with open(filepath, 'wb') as f:
                f.write(b'short')
            cp = DownloadCheckpoint(request=request, filepath=filepath,
                                    basedir=os.path.join(tmpdir, 'cp'),
                                    headers=headers, part_size=part_size)
            cp.doffset = offset
            cp.dcrc64 = 0
            cp.dump()
            cp.load()
            self.assertFalse(cp.loaded)

            # destination file large enough
            with open(filepath, 'wb') as f:
                f.write(b'\x00' * offset)
            cp = DownloadCheckpoint(request=request, filepath=filepath,
                                    basedir=os.path.join(tmpdir, 'cp'),
                                    headers=headers, part_size=part_size)
            cp.doffset = offset
            cp.dcrc64 = 0
            cp.dump()
            cp.load()
            self.assertTrue(cp.loaded)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
