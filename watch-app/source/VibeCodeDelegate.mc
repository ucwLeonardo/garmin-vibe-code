using Toybox.Attention;
using Toybox.WatchUi;

class VibeCodeDelegate extends WatchUi.BehaviorDelegate {
    var view as VibeCodeView;

    function initialize(v as VibeCodeView) {
        BehaviorDelegate.initialize();
        view = v;
    }

    function onSelect() as Boolean {
        if (view.state == STATE_PROMPT && !view.promptId.equals("")) {
            VibeCodeComms.sendResponse(view.promptId, "allow");
            // Short confirmation vibration
            if (Attention has :vibrate) {
                Attention.vibrate([
                    new Attention.VibeProfile(100, 200)
                ]);
            }
            view.showConfirmation("APPROVED");
            return true;
        }
        return false;
    }

    function onBack() as Boolean {
        if (view.state == STATE_PROMPT && !view.promptId.equals("")) {
            VibeCodeComms.sendResponse(view.promptId, "deny");
            // Double vibration for deny
            if (Attention has :vibrate) {
                Attention.vibrate([
                    new Attention.VibeProfile(100, 150),
                    new Attention.VibeProfile(0, 100),
                    new Attention.VibeProfile(100, 150)
                ]);
            }
            view.showConfirmation("DENIED");
            return true;
        }
        return false;
    }

    function onPreviousPage() as Boolean {
        if (view.state == STATE_PROMPT) {
            view.scrollUp();
            return true;
        }
        return false;
    }

    function onNextPage() as Boolean {
        if (view.state == STATE_PROMPT) {
            view.scrollDown();
            return true;
        }
        return false;
    }
}
