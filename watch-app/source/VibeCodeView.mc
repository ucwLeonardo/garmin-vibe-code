using Toybox.Graphics;
using Toybox.WatchUi;

enum ViewState {
    STATE_IDLE,
    STATE_PROMPT,
    STATE_SELECTION,
    STATE_CONFIRMED
}

class VibeCodeView extends WatchUi.View {
    var state as ViewState = STATE_IDLE;
    var promptId as String = "";
    var toolName as String = "";
    var summary as String = "";
    var confirmText as String = "";
    var scrollOffset as Number = 0;
    var confirmTimer as Toybox.Timer.Timer?;

    // Queue tracking
    var promptQueue as Array<Dictionary> = [];
    var currentQueueIndex as Number = 0;
    var queueCount as Number = 0;

    // Session/agent identity
    var sessionName as String = "";
    var agentType as String = "";

    // Selection navigation
    var promptType as String = "permission";
    var selectionOptions as Array<String> = [];
    var selectedOptionIndex as Number = 0;

    hidden var cachedLines as Array<String>?;

    function initialize() {
        View.initialize();
    }

    function onLayout(dc as Dc) as Void {
    }

    function onUpdate(dc as Dc) as Void {
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_BLACK);
        dc.clear();

        var w = dc.getWidth();
        var h = dc.getHeight();

        switch (state) {
            case STATE_IDLE:
                drawIdle(dc, w, h);
                break;
            case STATE_PROMPT:
                drawPrompt(dc, w, h);
                break;
            case STATE_SELECTION:
                drawSelection(dc, w, h);
                break;
            case STATE_CONFIRMED:
                drawConfirmed(dc, w, h);
                break;
        }
    }

    hidden function drawIdle(dc as Dc, w as Number, h as Number) as Void {
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(w / 2, h / 2 - 30, Graphics.FONT_MEDIUM, "VibeCode", Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(w / 2, h / 2, Graphics.FONT_SMALL, "Waiting...", Graphics.TEXT_JUSTIFY_CENTER);
        dc.drawText(w / 2, h / 2 + 24, Graphics.FONT_XTINY, "Ready for prompts", Graphics.TEXT_JUSTIFY_CENTER);
    }

    hidden function drawPrompt(dc as Dc, w as Number, h as Number) as Void {
        var margin = 4;
        var lineH = 18;
        var headerH = 28;
        var footerH = 20;

        // Header: session:agent + queue position
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        var headerLabel = "[" + sessionName + ":" + agentType + "]";
        if (queueCount > 1) {
            headerLabel = headerLabel + " " + (currentQueueIndex + 1) + "/" + queueCount;
        }
        dc.drawText(margin, 1, Graphics.FONT_XTINY, headerLabel, Graphics.TEXT_JUSTIFY_LEFT);

        // Tool name
        dc.setColor(Graphics.COLOR_BLUE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(w / 2, 14, Graphics.FONT_XTINY, toolName, Graphics.TEXT_JUSTIFY_CENTER);
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawLine(margin, headerH, w - margin, headerH);

        // Body: word-wrapped summary with scroll
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        var lines = wrapText(dc, summary, w - margin * 2);
        var maxVisible = (h - headerH - footerH) / lineH;
        var y = headerH + 2;

        for (var i = scrollOffset; i < lines.size() && i < scrollOffset + maxVisible; i++) {
            dc.drawText(margin, y, Graphics.FONT_XTINY, lines[i], Graphics.TEXT_JUSTIFY_LEFT);
            y += lineH;
        }

        // Scroll indicators
        if (scrollOffset > 0) {
            dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(w - 10, headerH + 2, Graphics.FONT_XTINY, "^", Graphics.TEXT_JUSTIFY_CENTER);
        }
        if (scrollOffset + maxVisible < lines.size()) {
            dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
            dc.drawText(w - 10, h - footerH - lineH, Graphics.FONT_XTINY, "v", Graphics.TEXT_JUSTIFY_CENTER);
        }

        // Footer
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawLine(margin, h - footerH, w - margin, h - footerH);
        dc.setColor(Graphics.COLOR_GREEN, Graphics.COLOR_TRANSPARENT);
        var footerText = "SEL=OK  BACK=Deny";
        if (queueCount > 1) {
            footerText = "SEL=OK  BACK=Deny  M=Next";
        }
        dc.drawText(w / 2, h - footerH + 1, Graphics.FONT_XTINY, footerText, Graphics.TEXT_JUSTIFY_CENTER);
    }

    hidden function drawSelection(dc as Dc, w as Number, h as Number) as Void {
        var margin = 4;
        var lineH = 18;
        var headerH = 16;
        var questionH = 20;
        var footerH = 20;

        // Header: session:agent
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        var headerLabel = "[" + sessionName + ":" + agentType + "]";
        if (queueCount > 1) {
            headerLabel = headerLabel + " " + (currentQueueIndex + 1) + "/" + queueCount;
        }
        dc.drawText(margin, 1, Graphics.FONT_XTINY, headerLabel, Graphics.TEXT_JUSTIFY_LEFT);

        // Question text
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        dc.drawText(margin, headerH, Graphics.FONT_XTINY, summary, Graphics.TEXT_JUSTIFY_LEFT);
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawLine(margin, headerH + questionH, w - margin, headerH + questionH);

        // Options list
        var optionsStartY = headerH + questionH + 2;
        var maxVisible = (h - optionsStartY - footerH) / lineH;
        var startIdx = 0;

        // Scroll options if needed
        if (selectedOptionIndex >= maxVisible) {
            startIdx = selectedOptionIndex - maxVisible + 1;
        }

        for (var i = startIdx; i < selectionOptions.size() && (i - startIdx) < maxVisible; i++) {
            var y = optionsStartY + (i - startIdx) * lineH;
            if (i == selectedOptionIndex) {
                dc.setColor(Graphics.COLOR_CYAN, Graphics.COLOR_TRANSPARENT);
                dc.drawText(margin, y, Graphics.FONT_XTINY, "> " + selectionOptions[i], Graphics.TEXT_JUSTIFY_LEFT);
            } else {
                dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
                dc.drawText(margin + 12, y, Graphics.FONT_XTINY, selectionOptions[i], Graphics.TEXT_JUSTIFY_LEFT);
            }
        }

        // Footer
        dc.setColor(Graphics.COLOR_DK_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawLine(margin, h - footerH, w - margin, h - footerH);
        dc.setColor(Graphics.COLOR_GREEN, Graphics.COLOR_TRANSPARENT);
        dc.drawText(w / 2, h - footerH + 1, Graphics.FONT_XTINY, "SEL=Pick  BACK=Cancel", Graphics.TEXT_JUSTIFY_CENTER);
    }

    hidden function drawConfirmed(dc as Dc, w as Number, h as Number) as Void {
        var isApproved = confirmText.equals("APPROVED") || confirmText.equals("SELECTED");
        dc.setColor(isApproved ? Graphics.COLOR_GREEN : Graphics.COLOR_RED, Graphics.COLOR_TRANSPARENT);
        dc.drawText(w / 2, h / 2 - 12, Graphics.FONT_MEDIUM, confirmText, Graphics.TEXT_JUSTIFY_CENTER);
    }

    function wrapText(dc as Dc, text as String, maxWidth as Number) as Array<String> {
        if (cachedLines != null) {
            return cachedLines;
        }

        var result = [] as Array<String>;
        var rawLines = splitString(text, '\n');

        for (var li = 0; li < rawLines.size(); li++) {
            var line = rawLines[li];
            if (line.length() == 0) {
                result.add("");
                continue;
            }

            var words = splitString(line, ' ');
            var current = "";

            for (var wi = 0; wi < words.size(); wi++) {
                var word = words[wi];
                var test = current.length() == 0 ? word : current + " " + word;
                if (dc.getTextWidthInPixels(test, Graphics.FONT_XTINY) <= maxWidth) {
                    current = test;
                } else {
                    if (current.length() > 0) {
                        result.add(current);
                    }
                    current = word;
                }
            }
            if (current.length() > 0) {
                result.add(current);
            }
        }

        cachedLines = result;
        return result;
    }

    hidden function splitString(str as String, delim as Char) as Array<String> {
        var result = [] as Array<String>;
        var start = 0;
        var delimStr = delim.toString();

        for (var i = 0; i < str.length(); i++) {
            if (str.substring(i, i + 1).equals(delimStr)) {
                result.add(str.substring(start, i));
                start = i + 1;
            }
        }
        result.add(str.substring(start, str.length()));
        return result;
    }

    function showPrompt(queue as Array<Dictionary>, index as Number) as Void {
        promptQueue = queue;
        currentQueueIndex = index;
        queueCount = queue.size();

        var current = queue[index] as Dictionary;
        promptId = current.get("id") as String;
        toolName = current.get("tool_name") as String;
        summary = current.get("summary") as String;
        sessionName = current.get("session_name") as String;
        agentType = current.get("agent_type") as String;
        promptType = current.get("prompt_type") as String;

        scrollOffset = 0;
        cachedLines = null;

        if (promptType != null && promptType.equals("selection")) {
            selectionOptions = current.get("options") as Array<String>;
            if (selectionOptions == null) {
                selectionOptions = [];
            }
            selectedOptionIndex = 0;
            state = STATE_SELECTION;
        } else {
            state = STATE_PROMPT;
        }
        WatchUi.requestUpdate();
    }

    function showConfirmation(text as String) as Void {
        confirmText = text;
        state = STATE_CONFIRMED;
        cachedLines = null;
        WatchUi.requestUpdate();

        // Return to idle after 2 seconds
        confirmTimer = new Toybox.Timer.Timer();
        confirmTimer.start(method(:onConfirmTimeout), 2000, false);
    }

    function onConfirmTimeout() as Void {
        state = STATE_IDLE;
        promptId = "";
        confirmTimer = null;
        WatchUi.requestUpdate();
    }

    function scrollUp() as Void {
        if (scrollOffset > 0) {
            scrollOffset -= 1;
            WatchUi.requestUpdate();
        }
    }

    function scrollDown() as Void {
        scrollOffset += 1;
        WatchUi.requestUpdate();
    }

    function moveSelectionUp() as Void {
        if (selectedOptionIndex > 0) {
            selectedOptionIndex -= 1;
            WatchUi.requestUpdate();
        }
    }

    function moveSelectionDown() as Void {
        if (selectionOptions != null && selectedOptionIndex < selectionOptions.size() - 1) {
            selectedOptionIndex += 1;
            WatchUi.requestUpdate();
        }
    }
}
