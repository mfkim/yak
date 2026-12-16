import { useEffect, useRef, type InputHTMLAttributes } from "react";

type ImeInputProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  | "defaultValue"
  | "onChange"
  | "onCompositionEnd"
  | "onCompositionStart"
  | "value"
> & {
  value: string;
  onValueChange: (value: string) => void;
};

export function ImeInput({ value, onValueChange, ...props }: ImeInputProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const isComposing = useRef(false);

  useEffect(() => {
    const input = inputRef.current;
    if (input && !isComposing.current && input.value !== value) {
      input.value = value;
    }
  }, [value]);

  return (
    <input
      ref={inputRef}
      {...props}
      defaultValue={value}
      onChange={(event) => {
        if (isComposing.current) {
          return;
        }
        onValueChange(event.currentTarget.value);
      }}
      onCompositionStart={() => {
        isComposing.current = true;
      }}
      onCompositionEnd={(event) => {
        isComposing.current = false;
        onValueChange(event.currentTarget.value);
      }}
    />
  );
}
