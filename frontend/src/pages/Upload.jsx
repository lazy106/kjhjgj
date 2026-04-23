import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload as UploadIcon, FileText, Lock, AlertCircle, CheckCircle } from 'lucide-react';
import { uploadAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function Upload() {
  const [file, setFile] = useState(null);
  const [password, setPassword] = useState('');
  const [needsPassword, setNeedsPassword] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const navigate = useNavigate();

  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile?.type === 'application/pdf') {
      setFile(droppedFile);
    } else {
      toast.error('Please upload a PDF file');
    }
  }, []);

  const handleFileChange = (e) => {
    const selected = e.target.files[0];
    if (selected) setFile(selected);
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setResult(null);
    try {
      const res = await uploadAPI.uploadPDF(file, needsPassword ? password : null);
      setResult(res.data);
      toast.success(`${res.data.transaction_count} transactions extracted!`);
    } catch (err) {
      const detail = err.response?.data?.detail || 'Upload failed';
      if (detail.includes('password') || detail.includes('Password')) {
        setNeedsPassword(true);
        toast.error('This PDF is password-protected. Please enter the password.');
      } else {
        toast.error(detail);
      }
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Upload Statement</h1>
        <p className="text-gray-500 mt-1">
          Upload your bank PDF statement to extract and categorize transactions
        </p>
      </div>

      <div
        className={`border-2 border-dashed rounded-2xl p-12 text-center transition-colors ${
          dragActive
            ? 'border-primary-500 bg-primary-50'
            : file
            ? 'border-green-300 bg-green-50'
            : 'border-gray-300 hover:border-primary-400 bg-white'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        {file ? (
          <div className="space-y-3">
            <FileText className="w-12 h-12 text-green-500 mx-auto" />
            <p className="text-lg font-medium text-gray-900">{file.name}</p>
            <p className="text-sm text-gray-500">
              {(file.size / 1024 / 1024).toFixed(2)} MB
            </p>
            <button
              onClick={() => {
                setFile(null);
                setResult(null);
              }}
              className="text-sm text-red-500 hover:text-red-700"
            >
              Remove
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            <UploadIcon className="w-12 h-12 text-gray-400 mx-auto" />
            <div>
              <p className="text-lg font-medium text-gray-700">
                Drag & drop your PDF here
              </p>
              <p className="text-sm text-gray-500 mt-1">or click to browse</p>
            </div>
            <label className="inline-flex items-center gap-2 px-6 py-2.5 bg-primary-600 text-white rounded-lg cursor-pointer hover:bg-primary-700 transition-colors">
              <UploadIcon className="w-4 h-4" />
              Browse Files
              <input
                type="file"
                accept=".pdf"
                onChange={handleFileChange}
                className="hidden"
              />
            </label>
          </div>
        )}
      </div>

      {needsPassword && (
        <div className="mt-4 p-4 bg-amber-50 border border-amber-200 rounded-xl">
          <div className="flex items-center gap-2 mb-2">
            <Lock className="w-4 h-4 text-amber-600" />
            <span className="text-sm font-medium text-amber-800">
              Password Protected PDF
            </span>
          </div>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter PDF password"
            className="w-full px-4 py-2.5 border border-amber-300 rounded-lg focus:ring-2 focus:ring-amber-500 focus:border-amber-500 outline-none"
          />
        </div>
      )}

      {file && !result && (
        <div className="mt-4 flex items-center gap-3">
          <label className="flex items-center gap-2 text-sm text-gray-600">
            <input
              type="checkbox"
              checked={needsPassword}
              onChange={(e) => setNeedsPassword(e.target.checked)}
              className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
            />
            PDF is password-protected
          </label>
        </div>
      )}

      {file && !result && (
        <button
          onClick={handleUpload}
          disabled={uploading || (needsPassword && !password)}
          className="mt-6 w-full bg-gradient-to-r from-primary-600 to-primary-700 text-white py-3 rounded-xl font-medium hover:from-primary-700 hover:to-primary-800 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {uploading ? (
            <>
              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white" />
              Processing...
            </>
          ) : (
            <>
              <UploadIcon className="w-5 h-5" />
              Upload & Extract
            </>
          )}
        </button>
      )}

      {result && (
        <div className="mt-6 p-6 bg-green-50 border border-green-200 rounded-2xl">
          <div className="flex items-center gap-3 mb-4">
            <CheckCircle className="w-6 h-6 text-green-600" />
            <h3 className="text-lg font-semibold text-green-800">
              Upload Successful!
            </h3>
          </div>
          <div className="space-y-2 text-sm text-green-700">
            <p>
              <span className="font-medium">File:</span> {result.filename}
            </p>
            <p>
              <span className="font-medium">Transactions extracted:</span>{' '}
              {result.transaction_count}
            </p>
          </div>
          <div className="mt-4 flex gap-3">
            <button
              onClick={() => navigate('/transactions')}
              className="px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 transition-colors"
            >
              View Transactions
            </button>
            <button
              onClick={() => navigate('/')}
              className="px-4 py-2 bg-white text-green-700 border border-green-300 rounded-lg text-sm font-medium hover:bg-green-50 transition-colors"
            >
              Go to Dashboard
            </button>
          </div>
        </div>
      )}

      <div className="mt-8 p-4 bg-blue-50 border border-blue-200 rounded-xl">
        <div className="flex items-start gap-2">
          <AlertCircle className="w-5 h-5 text-blue-500 mt-0.5 flex-shrink-0" />
          <div className="text-sm text-blue-700">
            <p className="font-medium mb-1">Supported Formats</p>
            <ul className="list-disc list-inside space-y-0.5 text-blue-600">
              <li>Bank statement PDFs with tabular transaction data</li>
              <li>Password-protected PDFs (enter password above)</li>
              <li>
                Transactions are auto-categorized using AI
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
