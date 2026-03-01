using Toybox.Attention;
using Toybox.WatchUi;

class VibeCodeDelegate extends WatchUi.BehaviorDelegate {
    var view as VibeCodeView;

    function initialize(v as VibeCodeView) {
        BehaviorDelegate.initialize();
        view = v;
    }

    hidden function vibrateApprove() as Void {
        if (Attention has :vibrate) {
            Attention.vibrate([
                new Attention.VibeProfile(100, 200)
            ]);
        }
    }

    hidden function vibrateDeny() as Void {
        if (Attention has :vibrate) {
            Attention.vibrate([
                new Attention.VibeProfile(100, 150),
                new Attention.VibeProfile(0, 100),
                new Attention.VibeProfile(100, 150)
            ]);
        }
    }

    function onSelect() as Boolean {
        if (view.state == STATE_PROMPT && !view.promptId.equals("")) {
            VibeCodeComms.sendResponse(view.promptId, "allow");
            vibrateApprove();
            view.showConfirmation("APPROVED");
            return true;
        } else if (view.state == STATE_SELECTION && !view.promptId.equals("")) {
            var selectedLabel = view.selectionOptions[view.selectedOptionIndex] as String;
            VibeCodeComms.sendSelectionResponse(view.promptId, selectedLabel);
            vibrateApprove();
            view.showConfirmation("SELECTED");
            return true;
        } else if (view.state == STATE_IDLE) {
            VibeCodeComms.sendKeystroke("enter");
            return true;
        }
        return false;
    }

    function onBack() as Boolean {
        if (view.state == STATE_PROMPT && !view.promptId.equals("")) {
            VibeCodeComms.sendResponse(view.promptId, "deny");
            vibrateDeny();
            view.showConfirmation("DENIED");
            return true;
        } else if (view.state == STATE_SELECTION && !view.promptId.equals("")) {
            VibeCodeComms.sendResponse(view.promptId, "deny");
            vibrateDeny();
            view.showConfirmation("CANCELLED");
            return true;
        }
        return false;
    }

    function onMenu() as Boolean {
        // Cycle through queue
        if (view.promptQueue.size() > 1) {
            var next = (view.currentQueueIndex + 1) % view.promptQueue.size();
            view.showPrompt(view.promptQueue, next);
            return true;
        }
        return false;
    }

    function onPreviousPage() as Boolean {
        if (view.state == STATE_PROMPT) {
            view.scrollUp();
        } else if (view.state == STATE_SELECTION) {
            view.moveSelectionUp();
        } else if (view.state == STATE_IDLE) {
            VibeCodeComms.sendKeystroke("up");
        }
        return true;
    }

    function onNextPage() as Boolean {
        if (view.state == STATE_PROMPT) {
            view.scrollDown();
        } else if (view.state == STATE_SELECTION) {
            view.moveSelectionDown();
        } else if (view.state == STATE_IDLE) {
            VibeCodeComms.sendKeystroke("down");
        }
        return true;
    }
}
