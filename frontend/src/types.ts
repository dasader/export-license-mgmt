export interface ControlItem {
  control_number: string;
  description: string;
  children: ControlItem[];
}
