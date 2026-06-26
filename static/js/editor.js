/**
 * Quill rich text editor initialization for article forms.
 */

(function () {
  'use strict';

  const editorEl = document.getElementById('editor');
  const contentField = document.getElementById('id_content');
  const form = document.getElementById('articleForm');

  if (!editorEl || typeof Quill === 'undefined') return;

  const quill = new Quill('#editor', {
    theme: 'snow',
    modules: {
      toolbar: [
        [{ header: [1, 2, 3, false] }],
        ['bold', 'italic', 'underline', 'strike'],
        [{ list: 'ordered' }, { list: 'bullet' }],
        ['link', 'blockquote', 'code-block'],
        ['clean'],
      ],
    },
    placeholder: 'Write your article content...',
  });
  window.quillEditor = quill;

  // Load existing content
  if (contentField && contentField.value) {
    quill.root.innerHTML = contentField.value;
  }

  // Sync Quill content to hidden textarea on submit
  if (form) {
    form.addEventListener('submit', () => {
      contentField.value = quill.root.innerHTML;
    });
  }
})();
