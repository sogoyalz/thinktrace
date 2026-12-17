import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import { axeViolations } from '../../test/axe.ts';
import { Checkbox } from './Checkbox.tsx';
import { Input, PasswordInput, Select, Textarea } from './FormField.tsx';
import { RadioGroup } from './RadioGroup.tsx';

describe('Input, Textarea and Select', () => {
  it('connects the label, hint and error to the control', () => {
    render(
      <Input
        label="E-mail address"
        hint="We send a confirmation link."
        error="Enter an e-mail address."
        type="email"
      />,
    );
    const input = screen.getByRole('textbox', { name: 'E-mail address' });
    expect(input).toBeRequired();
    expect(input).toHaveAttribute('aria-invalid', 'true');
    expect(input).toHaveAccessibleDescription(
      'We send a confirmation link. Enter an e-mail address.',
    );
  });

  it('marks optional fields and leaves out empty descriptions', () => {
    render(<Textarea label="Notes" optional />);
    const box = screen.getByRole('textbox', { name: 'Notes (optional)' });
    expect(box).not.toBeRequired();
    expect(box).not.toHaveAttribute('aria-invalid');
    expect(box).not.toHaveAttribute('aria-describedby');
  });

  it('can hide the label visually but keep its name', () => {
    render(<Input label="Search problems" labelHidden />);
    expect(screen.getByText('Search problems')).toHaveClass('sr-only');
    expect(screen.getByRole('textbox', { name: 'Search problems' })).toBeInTheDocument();
  });

  it('takes typing and keyboard choices', async () => {
    const user = userEvent.setup();
    function Form() {
      const [level, setLevel] = useState('easy');
      return (
        <div>
          <Input label="Display name" />
          <Select
            label="Difficulty"
            value={level}
            onChange={(event) => {
              setLevel(event.target.value);
            }}
            options={[
              { value: 'easy', label: 'Easy' },
              { value: 'hard', label: 'Hard' },
            ]}
          />
        </div>
      );
    }
    render(<Form />);
    await user.tab();
    await user.keyboard('Asha');
    expect(screen.getByRole('textbox', { name: 'Display name' })).toHaveValue('Asha');
    await user.selectOptions(screen.getByRole('combobox', { name: 'Difficulty' }), 'Hard');
    expect(screen.getByRole('combobox', { name: 'Difficulty' })).toHaveValue('hard');
  });

  it('has no accessibility violations', async () => {
    const { container } = render(
      <form aria-label="Example">
        <Input label="Name" hint="As you want to be called." />
        <Textarea label="About you" error="Write at least one sentence." />
        <Select label="Theme" options={[{ value: 'light', label: 'Light' }]} />
      </form>,
    );
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('PasswordInput', () => {
  it('shows and hides what was typed, and says so', async () => {
    const user = userEvent.setup();
    render(
      <PasswordInput label="Password" hint="At least 12 characters." autoComplete="new-password" />,
    );
    const field = screen.getByLabelText('Password');
    expect(field).toHaveAttribute('type', 'password');
    expect(field).toHaveAccessibleDescription('At least 12 characters.');
    await user.type(field, 'correct horse');
    const toggle = screen.getByRole('button', { name: 'Show password' });
    expect(toggle).toHaveAttribute('aria-controls', field.id);
    await user.click(toggle);
    expect(field).toHaveAttribute('type', 'text');
    expect(field).toHaveValue('correct horse');
    expect(screen.getByRole('status')).toHaveTextContent('Your password is shown.');
    await user.click(screen.getByRole('button', { name: 'Hide password' }));
    expect(field).toHaveAttribute('type', 'password');
    expect(screen.getByRole('status')).toHaveTextContent('Your password is hidden.');
  });

  it('marks an error and has no accessibility violations', async () => {
    const { container } = render(<PasswordInput label="Password" error="Choose a password." />);
    expect(screen.getByLabelText('Password')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription('Choose a password.');
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('Checkbox', () => {
  it('toggles with Space and with its label', async () => {
    const user = userEvent.setup();
    render(<Checkbox label="Show captions" hint="Captions appear under the player." />);
    const box = screen.getByRole('checkbox', { name: 'Show captions' });
    expect(box).toHaveAccessibleDescription('Captions appear under the player.');
    await user.tab();
    await user.keyboard(' ');
    expect(box).toBeChecked();
    await user.click(screen.getByText('Show captions'));
    expect(box).not.toBeChecked();
  });

  it('shows an error', async () => {
    const { container } = render(
      <Checkbox label="I agree to the terms" error="Agree to the terms to continue." />,
    );
    expect(screen.getByRole('checkbox')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByRole('checkbox')).toHaveAccessibleDescription(
      'Agree to the terms to continue.',
    );
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('RadioGroup', () => {
  function Modes() {
    const [mode, setMode] = useState<'speak' | 'type' | null>(null);
    return (
      <RadioGroup
        legend="How do you want to answer?"
        hint="You can change this later."
        value={mode}
        onChange={setMode}
        options={[
          { value: 'speak', label: 'Speak', hint: 'Uses your microphone.' },
          { value: 'type', label: 'Type' },
        ]}
      />
    );
  }

  it('is a named group of radio buttons', async () => {
    const { container } = render(<Modes />);
    expect(
      screen.getByRole('group', { name: 'How do you want to answer?' }),
    ).toHaveAccessibleDescription('You can change this later.');
    expect(screen.getByRole('radio', { name: 'Speak' })).toHaveAccessibleDescription(
      'Uses your microphone.',
    );
    expect(await axeViolations(container)).toEqual([]);
  });

  it('selects with the keyboard', async () => {
    const user = userEvent.setup();
    render(<Modes />);
    await user.tab();
    expect(screen.getByRole('radio', { name: 'Speak' })).toHaveFocus();
    await user.keyboard(' ');
    expect(screen.getByRole('radio', { name: 'Speak' })).toBeChecked();
    await user.keyboard('{ArrowDown}');
    expect(screen.getByRole('radio', { name: 'Type' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'Speak' })).not.toBeChecked();
  });
});
