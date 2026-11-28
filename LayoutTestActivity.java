// SPDX-License-Identifier: Apache-2.0
package local.boo.keyboard;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.EditText;
import local.boo.keyboard.latin.RichInputMethodManager;
import local.boo.keyboard.latin.Subtype;

/** Unsaved scratch editor; the exported entry is protected by android.permission.DUMP. */
public class LayoutTestActivity extends Activity {
    private EditText editor;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        RichInputMethodManager.init(getApplicationContext());
        selectRequestedLayout(getIntent());
        editor = new EditText(this);
        editor.setGravity(Gravity.TOP);
        editor.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        updateLabel();
        setContentView(editor);
        editor.requestFocus();
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
    }

    @Override protected void onResume() {
        super.onResume();
        if (editor != null) updateLabel();
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        selectRequestedLayout(intent);
        updateLabel();
    }

    private void selectRequestedLayout(Intent intent) {
        final String layout = intent.getStringExtra("layout");
        if (layout == null) return;
        if (!BooLayouts.select(this, layout)) {
            throw new IllegalStateException("Layout selection was not saved");
        }
    }

    @Override public void dump(String prefix, java.io.FileDescriptor fd,
            java.io.PrintWriter writer, String[] args) {
        final RichInputMethodManager manager = RichInputMethodManager.getInstance();
        final Subtype current = manager.getCurrentSubtype();
        boolean qwertyEnabled = false;
        for (Subtype subtype : manager.getEnabledSubtypes(false)) {
            if ("qwerty".equals(subtype.getKeyboardLayoutSet())
                    && "en_US".equals(subtype.getLocaleObject().toString())) qwertyEnabled = true;
        }
        // Diagnostic receipt only: never dump editor text or other preferences.
        writer.println(prefix + "Active BOO layout = "
                + (current == null ? "none" : current.getKeyboardLayoutSet()));
        writer.println(prefix + "US QWERTY enabled = " + qwertyEnabled);
        writer.println(prefix + "Active BOO locale = "
                + (current == null ? "none" : current.getLocaleObject().toString()));
        writer.println(prefix + "Scratch focused = " + editor.hasWindowFocus());
        writer.println(prefix + "Scratch selection = " + editor.getSelectionStart() + "," + editor.getSelectionEnd());
        writer.println(prefix + "Scratch composing = "
                + android.view.inputmethod.BaseInputConnection.getComposingSpanStart(editor.getText()) + ","
                + android.view.inputmethod.BaseInputConnection.getComposingSpanEnd(editor.getText()));
        writer.println(prefix + "Scratch length = " + editor.length());
        // Protected fixture receipt, never raw editor text or another app's contents.
        try {
            final byte[] digest = java.security.MessageDigest.getInstance("SHA-256").digest(
                    editor.getText().toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
            final StringBuilder hex = new StringBuilder();
            for (byte b : digest) hex.append(String.format(java.util.Locale.ROOT, "%02x", b & 255));
            writer.println(prefix + "Scratch digest = " + hex);
        } catch (java.security.NoSuchAlgorithmException impossible) {
            throw new AssertionError(impossible);
        }
        final local.boo.keyboard.keyboard.MainKeyboardView view =
                local.boo.keyboard.keyboard.KeyboardSwitcher.getInstance().getMainKeyboardView();
        if (view != null && view.isShown() && view.getKeyboard() != null) {
            final int[] origin = new int[2];
            view.getLocationOnScreen(origin);
            final int x = origin[0] + view.getPaddingLeft(), y = origin[1] + view.getPaddingTop();
            final local.boo.keyboard.keyboard.Keyboard keyboard = view.getKeyboard();
            writer.println(prefix + "BOO element = " + keyboard.mId.mElementId);
            for (local.boo.keyboard.keyboard.Key key : keyboard.getSortedKeys()) {
                if (key.getCode() == -115) writer.println(prefix + "BOO language label = " + key.getLabel());
                if (!key.isSpacer()) writer.println(prefix + "BOO key " + key.getCode() + " = "
                        + (x + key.getX() + key.getWidth()/2) + "," + (y + key.getY() + key.getHeight()/2));
            }
            final android.graphics.RectF pad = view.getBooCursorBounds();
            if (!pad.isEmpty()) {
                pad.offset(origin[0], origin[1]);
                writer.println(prefix + "Cursor pad bounds = " + (int)pad.left + ","
                        + (int)pad.top + "," + (int)pad.right + "," + (int)pad.bottom);
            }
        }
    }

    private void updateLabel() {
        final Subtype current = RichInputMethodManager.getInstance().getCurrentSubtype();
        final String name = current == null || BooLayouts.isSplitLayout(current.getKeyboardLayoutSet())
                ? "2Thumbs" : "2Thumbs · " + ("qwerty".equals(current.getKeyboardLayoutSet())
                    ? "QWERTY" : current.getKeyboardLayoutSet());
        editor.setHint(name + " — synthetic text only; privileged diagnostics expose input fingerprints. No network upload.");
        editor.setContentDescription("Active layout: " + name);
    }
}
