import { TextLink } from '../../components/ui/Link.tsx';
import { InfoPage, OwnerTodo } from './InfoPage.tsx';

export function AccessibilityPage() {
  return (
    <InfoPage title="Accessibility">
      <p>
        ThinkTrace aims to meet the Web Content Accessibility Guidelines (WCAG) 2.2 at level AA, so
        that everyone can practise, whatever the way they use a computer.
      </p>
      <h2>What you can do</h2>
      <ul>
        <li>Use every page with a keyboard alone, and with a screen reader.</li>
        <li>Read captions and a full transcript for every piece of audio.</li>
        <li>
          Answer everything in writing instead of speaking: turn on “Type my answers instead of
          speaking” in <TextLink to="/settings">Settings</TextLink>.
        </li>
        <li>Choose a light or dark theme, or follow your device.</li>
        <li>Turn off animations, or let ThinkTrace follow your device’s reduced-motion setting.</li>
        <li>Zoom text to 200% without losing content.</li>
      </ul>
      <h2>Known problems</h2>
      <OwnerTodo>
        List anything that does not work well yet, from the keyboard and screen-reader checks before
        launch.
      </OwnerTodo>
      <h2>Tell us about a problem</h2>
      <OwnerTodo>
        Add a contact address for accessibility problems, and how quickly people can expect an
        answer.
      </OwnerTodo>
    </InfoPage>
  );
}
