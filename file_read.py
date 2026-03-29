class FileRangeReader:
    """文件范围读取器，支持各种边界情况和选项"""
    
    def __init__(self, filename, encoding='utf-8'):
        self.filename = filename
        self.encoding = encoding
        self.lines = None
        
    def load_file(self):
        """加载文件到内存"""
        try:
            with open(self.filename, 'r', encoding=self.encoding) as file:
                self.lines = file.readlines()
            return True
        except Exception as e:
            print(f"加载文件失败: {e}")
            return False
    
    def get_line_lengths(self):
        """获取每行的长度（包含换行符）"""
        if not self.lines:
            self.load_file()
        return [len(line) for line in self.lines]
    
    def read_range(self, start_line, start_char, end_line, end_char, 
                  include_newlines=True, trim_spaces=False):
        """
        读取指定范围的内容
        
        参数:
            include_newlines: 是否包含换行符
            trim_spaces: 是否去除首尾空白字符
        """
        if not self.lines:
            if not self.load_file():
                return None
        
        # 验证和调整参数
        start_line, start_char = self._adjust_position(start_line, start_char)
        end_line, end_char = self._adjust_position(end_line, end_char)
        
        if start_line > end_line or (start_line == end_line and start_char > end_char):
            # 如果起始位置在结束位置之后，交换它们
            start_line, end_line = end_line, start_line
            start_char, end_char = end_char, start_char
        
        result_parts = []
        
        if start_line == end_line:
            # 单行情况
            line = self.lines[start_line - 1]
            start_idx = max(0, min(start_char - 1, len(line) - 1))
            end_idx = max(0, min(end_char - 1, len(line) - 1))
            
            if start_idx <= end_idx:
                content = line[start_idx:end_idx + 1]
            else:
                content = ''
                
            result_parts.append(content)
        else:
            # 多行情况
            # 起始行
            first_line = self.lines[start_line - 1]
            start_idx = max(0, min(start_char - 1, len(first_line) - 1))
            
            if include_newlines:
                result_parts.append(first_line[start_idx:])
            else:
                content = first_line[start_idx:].rstrip('\n\r')
                result_parts.append(content)
            
            # 中间行
            for i in range(start_line, end_line - 1):
                if include_newlines:
                    result_parts.append(self.lines[i])
                else:
                    content = self.lines[i].rstrip('\n\r')
                    result_parts.append(content)
            
            # 结束行
            last_line = self.lines[end_line - 1]
            end_idx = max(0, min(end_char - 1, len(last_line) - 1))
            
            if include_newlines:
                result_parts.append(last_line[:end_idx + 1])
            else:
                content = last_line[:end_idx + 1].rstrip('\n\r')
                result_parts.append(content)
        
        result = ''.join(result_parts)
        
        if trim_spaces:
            result = result.strip()
        
        return result
    
    def _adjust_position(self, line, char):
        """调整位置到有效范围内"""
        if line < 1:
            line = 1
        elif self.lines and line > len(self.lines):
            line = len(self.lines)
        
        if char < 1:
            char = 1
        elif self.lines and line >= 1 and line <= len(self.lines):
            max_chars = len(self.lines[line - 1])
            if char > max_chars:
                char = max_chars
        
        return line, char
    
