import {
  useEffect,
  useImperativeHandle,
  useRef,
  type InputHTMLAttributes,
  type Ref,
} from "react";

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
  inputRef?: Ref<HTMLInputElement | null>;
};

export function ImeInput({
  value,
  onValueChange,
  inputRef: externalRef,
  ...props
}: ImeInputProps) {
  const internalRef = useRef<HTMLInputElement>(null);
  const isComposing = useRef(false);

  useImperativeHandle(
    externalRef,
    () => internalRef.current as HTMLInputElement,
    [],
  );

  useEffect(() => {
    const input = internalRef.current;
    if (input && !isComposing.current && input.value !== value) {
      input.value = value;
    }
  }, [value]);

  return (
    <input
      ref={internalRef}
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
